"""TrackFlow API for incident analysis."""

import csv
from contextlib import asynccontextmanager
import logging
import os
import re
import secrets
import time
from collections import OrderedDict
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from packages.incident_analyzer.exporter import export_metrics
from packages.incident_analyzer.metrics import calculate_metrics
from packages.incident_analyzer.parser import parse_incidents
from services.api.routes.suppliers import router as suppliers_router
from services.api.routes.auth import router as auth_router
from services.api.routes.users import router as users_router
from services.api.routes.profiles import router as profiles_router
from services.api.routes.records import router as records_router
from services.api.routes.inventory import router as inventory_router
from services.api.routes.telemetry import router as telemetry_router
from services.reporting.routes import router as reporting_router
from services.api.routes.incidents import incident_auth_dependency, router as incident_manager_router
from services.api.routes.incidents import IncidentAnalysisResponse
from services.api.routes.telemetry import publish_event
from services.api.routes.telemetry import opaque_hash
from services.api.auth import get_current_user
from services.api.database import engine
from sqlmodel import SQLModel

# Register inventory tables before metadata.create_all is called.
from services.api import inventory_models as _inventory_models
from services.api import telemetry_models as _telemetry_models


def allowed_origins() -> list[str]:
    origins = [
        "http://localhost:3000", "http://127.0.0.1:3000",
        "http://localhost:5173", "http://127.0.0.1:5173",
    ]
    codespace_name = os.environ.get("CODESPACE_NAME")
    if codespace_name:
        domain = os.environ.get(
            "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
        origins.extend(
            f"https://{codespace_name}-{port}.{domain}"
            for port in ("3000", "3001", "4173")
        )
    origins.extend(
        origin.strip() for origin in os.environ.get("TRACKFLOW_CORS_ORIGINS", "").split(",")
        if origin.strip() and origin.strip() != "*"
    )
    return origins


def codespace_origin_regex() -> str | None:
    """Match forwarded frontend ports for this Codespace only."""
    codespace_name = os.environ.get("CODESPACE_NAME")
    if not codespace_name:
        return None
    domain = os.environ.get(
        "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    return rf"https://{re.escape(codespace_name)}-\d+\.{re.escape(domain)}"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if engine is not None:
        SQLModel.metadata.create_all(engine)
        from sqlalchemy import inspect, text
        if "client" not in inspect(engine).get_table_names():
            _inventory_models.Client.__table__.create(engine, checkfirst=True)
        columns = {column["name"]
                   for column in inspect(engine).get_columns("sku")}
        if "minimum_stock" not in columns:
            with engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE sku ADD COLUMN minimum_stock INTEGER NOT NULL DEFAULT 0"))
        # Older databases predate client records and the SKU -> client link.
        # Backfill deterministic IDs before SKU queries depend on the column.
        client_id_added = "client_id" not in columns
        if client_id_added:
            with engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE sku ADD COLUMN client_id VARCHAR"))
        with engine.begin() as connection:
            if client_id_added:
                connection.execute(text(
                    "UPDATE sku SET client_id = substr(md5(client_name), 1, 8) || '-' || "
                    "substr(md5(client_name), 9, 4) || '-5' || substr(md5(client_name), 14, 3) || "
                    "'-a' || substr(md5(client_name), 18, 3) || '-' || substr(md5(client_name), 21, 12) "
                    "WHERE client_id IS NULL OR client_id = ''"
                ))
            connection.execute(text(
                "INSERT INTO client (client_id, name) "
                "SELECT DISTINCT s.client_id, s.client_name FROM sku s "
                "WHERE NOT EXISTS (SELECT 1 FROM client c WHERE c.client_id = s.client_id)"
            ))
        outbox_columns = {column["name"]
                          for column in inspect(engine).get_columns("telemetryoutbox")}
        if "next_attempt_at" not in outbox_columns:
            with engine.begin() as connection:
                connection.execute(text(
                    "ALTER TABLE telemetryoutbox ADD COLUMN next_attempt_at TIMESTAMP"))
    yield


app = FastAPI(title="TrackFlow API", lifespan=lifespan)
logger = logging.getLogger(__name__)
timing_logger = logging.getLogger("api.timing")


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request: Request, _exc: RequestValidationError) -> JSONResponse:
    try:
        path = request.url.path
        if path.endswith("/orders/inbound") or path.endswith("/orders/outbound"):
            order_type = "inbound" if path.endswith(
                "/orders/inbound") else "outbound"
            publish_event(f"{order_type}_order_validation_failed", {
                "warehouse": None, "client_id": None, "product_id": None,
                "product_category": None, "quantity": None,
                "reason_code": "request_schema", "field_group": "request_schema",
            })
        publish_event("api_validation_rejected", {
            "route_family": _telemetry_route_family(request.url.path),
            "method": request.method,
            "reason_code": "schema_validation",
            "field_group": "request_schema",
        })
    except Exception:
        logger.warning("Validation telemetry publication failed")
    return JSONResponse(status_code=422, content={"detail": "Request validation failed"})


@app.middleware("http")
async def log_request_timing(request: Request, call_next):
    started = time.perf_counter()
    status_code = 500
    route_family = _telemetry_route_family(request.url.path)
    try:
        response = await call_next(request)
        status_code = response.status_code
        if status_code in (401, 403):
            try:
                publish_event("access_denied", {
                    "route_family": route_family,
                    "role": None,
                    "reason_code": "unauthenticated" if status_code == 401 else "forbidden",
                })
            except Exception:
                logger.warning("Access-denied telemetry publication failed")
        return response
    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000
        if request.url.path != "/telemetry/events":
            try:
                if elapsed_ms >= 1000:
                    publish_event("api_request_slow", {
                        "route_family": route_family,
                        "method": request.method,
                        "status_code": status_code,
                        "duration_ms": int(elapsed_ms),
                        "threshold_ms": 1000,
                    })
                if status_code >= 500:
                    publish_event("api_request_failed", {
                        "route_family": route_family,
                        "method": request.method,
                        "status_code": status_code,
                        "failure_class": "server_error",
                    })
            except Exception:
                logger.warning("API telemetry publication failed")
        timing_logger.info(
            "%s %s -> %s | %.1fms",
            request.method,
            request.url.path,
            status_code,
            elapsed_ms,
        )


def _telemetry_route_family(path: str) -> str:
    if path.startswith("/inventory"):
        return "inventory_products" if "/products" in path else "inventory_orders"
    prefixes = {
        "/auth": "auth", "/profiles": "profiles", "/users": "users",
        "/suppliers": "suppliers", "/api/incidents": "incidents",
        "/incidents": "incidents", "/records": "records",
    }
    return next((family for prefix, family in prefixes.items() if path.startswith(prefix)), "backoffice_other")


app.include_router(suppliers_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(profiles_router)
app.include_router(records_router)
app.include_router(inventory_router)
app.include_router(telemetry_router)
app.include_router(reporting_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    logger.error("Unhandled API exception")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    # Codespaces forwarded-port hostnames vary by frontend tool/port; permit
    # only forwarded ports belonging to this Codespace.
    allow_origin_regex=codespace_origin_regex(),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type",
                   "X-Analysis-ID", "Idempotency-Key", "X-Request-ID"],
    expose_headers=["Content-Disposition"],
)
app.state.incident_results = OrderedDict()
app.state.incident_results_lock = Lock()
MAX_INCIDENT_RESULTS = 100


def _max_incident_results() -> int:
    # Preserve the original bounded cache policy without coupling it to the
    # manager router's dynamic configuration.
    return 100


@app.post("/api/incidents/analyze", response_model=IncidentAnalysisResponse)
def analyze_incidents(file: UploadFile = File(...), _current_user: dict = Depends(get_current_user)) -> dict:
    analysis_started = time.perf_counter()
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400, detail="El archivo debe tener extensión .csv")

    with TemporaryDirectory() as directory:
        input_path = Path(directory) / "incidents.csv"
        has_content = False
        with input_path.open("wb") as destination:
            while chunk := file.file.read(65536):
                has_content = has_content or bool(chunk.strip())
                destination.write(chunk)
        if not has_content:
            raise HTTPException(
                status_code=400, detail="El archivo CSV está vacío")
        try:
            metrics = calculate_metrics(parse_incidents(input_path))
        except UnicodeDecodeError as error:
            raise HTTPException(
                status_code=400, detail="El archivo debe estar codificado en UTF-8") from error
        except (csv.Error, ValueError) as error:
            raise HTTPException(
                status_code=400, detail="CSV inválido: revisa la cabecera y el formato del archivo") from error

    with app.state.incident_results_lock:
        analysis_id = secrets.token_urlsafe(32)
        while analysis_id in app.state.incident_results:
            analysis_id = secrets.token_urlsafe(32)
        app.state.incident_results[analysis_id] = metrics
        if len(app.state.incident_results) > _max_incident_results():
            app.state.incident_results.popitem(last=False)
    try:
        publish_event("incident_analysis_completed", {
            "analysis_id_hash": opaque_hash(analysis_id),
            "total_count": metrics.valid_total + metrics.invalid_total,
            "valid_count": metrics.valid_total,
            "invalid_count": metrics.invalid_total,
            "duration_ms": int((time.perf_counter() - analysis_started) * 1000),
        })
    except Exception:
        logger.warning("Incident analysis telemetry publication failed")
    return {
        "analysis_id": analysis_id,
        "summary": {
            "total": metrics.valid_total + metrics.invalid_total,
            "valid": metrics.valid_total,
            "invalid": metrics.invalid_total,
        },
        "errors": metrics.errors,
        "categories": metrics.categories,
        "statuses": metrics.statuses,
        "closed_satisfaction_average": (
            round(float(metrics.closed_satisfaction_average), 2)
            if metrics.closed_satisfaction_average is not None else None
        ),
    }


@app.get("/api/incidents/results/export", response_model=None)
def export_incidents(analysis_id: str | None = Header(default=None, alias="X-Analysis-ID"),
                     _current_user: dict = Depends(get_current_user)) -> Response:
    with app.state.incident_results_lock:
        metrics = app.state.incident_results.get(analysis_id)
    if metrics is None:
        raise HTTPException(
            status_code=404, detail="No se encontró el análisis solicitado o ha caducado")
    with TemporaryDirectory() as directory:
        output_path = Path(directory) / "results.csv"
        export_metrics(metrics, output_path)
        content = output_path.read_bytes()
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="results.csv"'},
    )


app.include_router(incident_manager_router)
