"""Validated telemetry intake backed by a durable outbox."""

import logging
from datetime import datetime, timedelta, timezone
import json
import hashlib
import hmac
import os
from pathlib import Path
from threading import Lock
import time
from typing import Any
from uuid import UUID, uuid4

import httpx
from jsonschema import Draft7Validator, FormatChecker
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select
from starlette.concurrency import run_in_threadpool

from .. import database
from ..auth import require_admin
from ..telemetry_models import TelemetryEvent, TelemetryOutbox
from services.telemetry import analysis as telemetry_analysis

logger = logging.getLogger(__name__)
router = APIRouter(tags=["telemetry"])
_SCHEMA_PATH = Path(__file__).resolve(
).parents[3] / "docs" / "telemetry" / "event-schemas.json"
with _SCHEMA_PATH.open(encoding="utf-8") as schema_file:
    _TELEMETRY_SCHEMA = json.load(schema_file)
_EVENT_VALIDATORS = {
    event_type: Draft7Validator(
        {"$ref": f"#/$defs/{event_type}",
            "$defs": _TELEMETRY_SCHEMA["$defs"]},
        format_checker=FormatChecker(),
    )
    for event_type in _TELEMETRY_SCHEMA["$defs"]
    if event_type not in {"eventEnvelope", "warehouse", "nullableWarehouse", "clientId",
                          "nullableClientId", "productId", "nullableProductId", "category",
                          "nullableCategory", "quantity", "nullableQuantity", "role",
                          "nullableRole", "reasonCode", "enumCode", "nonNegativeInteger",
                          "positiveInteger", "nonEmptyString", "nullableString", "stringArray"}
}
MAX_DELIVERY_ATTEMPTS = 8
MAX_RETRY_DELAY_SECONDS = 3600
_delivery_lock = Lock()
_report_cache_lock = Lock()
_REPORT_CACHE_TTL_SECONDS = 60
_report_cache: dict[tuple[datetime, datetime],
                    tuple[float, dict[str, Any]]] = {}

_INVENTORY_FIELDS = {
    "inbound_order_created": {"warehouse", "client_id", "product_id", "product_category", "quantity", "order_id"},
    "outbound_order_created": {"warehouse", "client_id", "product_id", "product_category", "quantity", "order_id"},
    "stock_threshold_triggered": {"warehouse", "client_id", "product_id", "product_category", "quantity", "threshold"},
    "direct_stock_edit_rejected": {"warehouse", "client_id", "product_id", "product_category", "quantity", "actor_role", "reason_code"},
    "inventory_discrepancy_detected": {"warehouse", "client_id", "product_id", "product_category", "quantity", "system_quantity", "quantity_delta", "audit_id"},
}

_EVENT_PROPERTIES = {
    "inventory_list_viewed": {"warehouse", "client_id", "product_id", "product_category", "quantity", "filter_count", "result_count_bucket"},
    "product_sku_lookup_performed": {"warehouse", "client_id", "product_id", "product_category", "quantity", "outcome", "duration_ms"},
    "inbound_order_validation_failed": {"warehouse", "client_id", "product_id", "product_category", "quantity", "reason_code", "field_group"},
    "outbound_order_validation_failed": {"warehouse", "client_id", "product_id", "product_category", "quantity", "reason_code", "field_group"},
    "login_succeeded": {"actor_role", "auth_method", "outcome"},
    "login_failed": {"auth_method", "reason_code", "outcome"},
    "access_denied": {"route_family", "role", "reason_code"},
    "api_request_slow": {"route_family", "method", "status_code", "duration_ms", "threshold_ms"},
    "api_request_failed": {"route_family", "method", "status_code", "failure_class"},
    "api_validation_rejected": {"route_family", "method", "reason_code", "field_group"},
    "backoffice_action_failed": {"module", "action", "failure_class", "request_id"},
    "backoffice_module_opened": {"module", "entry_point"},
    "inventory_order_form_abandoned": {"order_type", "warehouse", "step", "elapsed_seconds_bucket"},
    "supplier_record_created": {"supplier_id", "country", "category", "status"},
    "incident_analysis_completed": {"analysis_id_hash", "total_count", "valid_count", "invalid_count", "duration_ms"},
    "user_profile_updated": {"user_id_hash", "field_groups", "actor_role"},
    "web_vital_measured": {"metric", "value", "route_family", "page"},
    "session_expired": {"reason"},
}


def _validate_inventory_properties(event_type: str, properties: dict) -> None:
    allowed = _INVENTORY_FIELDS[event_type]
    if set(properties) - allowed:
        raise ValueError("Unapproved inventory telemetry properties")
    common = {"warehouse", "client_id",
              "product_id", "product_category", "quantity"}
    if not common.issubset(properties):
        raise ValueError("Missing required inventory telemetry properties")
    if properties["warehouse"] not in {"los_angeles", "zaragoza"}:
        raise ValueError("Invalid telemetry warehouse")
    if properties["product_category"] not in {"fashion", "electronics", "cosmetics"}:
        raise ValueError("Invalid telemetry category")
    if not isinstance(properties["quantity"], int) or isinstance(properties["quantity"], bool):
        raise ValueError("Invalid telemetry quantity")
    if not isinstance(properties["product_id"], str) or not properties["product_id"]:
        raise ValueError("Invalid telemetry identifier")
    try:
        UUID(properties["client_id"])
    except (ValueError, TypeError) as error:
        raise ValueError("Invalid telemetry client identifier") from error
    if event_type in {"inbound_order_created", "outbound_order_created"}:
        if not isinstance(properties.get("order_id"), str) or not properties["order_id"]:
            raise ValueError("Missing telemetry order identifier")
    if event_type == "stock_threshold_triggered":
        if not isinstance(properties.get("threshold"), int) or properties["threshold"] < 0:
            raise ValueError("Invalid stock threshold")
    if event_type == "direct_stock_edit_rejected":
        if properties.get("actor_role") not in {"admin", "manager", "user"}:
            raise ValueError("Invalid inventory actor role")
        if properties.get("reason_code") != "direct_edit_not_supported":
            raise ValueError("Invalid direct-edit reason code")
    if event_type == "inventory_discrepancy_detected":
        if not isinstance(properties.get("audit_id"), str) or not properties["audit_id"]:
            raise ValueError("Missing inventory audit identifier")
        if not isinstance(properties.get("system_quantity"), int) or not isinstance(properties.get("quantity_delta"), int):
            raise ValueError("Invalid inventory discrepancy values")
        if properties["system_quantity"] < 0 or properties["quantity"] < 0:
            raise ValueError("Invalid inventory discrepancy quantities")


def _validate_event_properties(event_type: str, properties: dict) -> None:
    schema = _TELEMETRY_SCHEMA["$defs"].get(event_type)
    if schema is None:
        raise ValueError("Unknown telemetry event type")
    property_schema = schema["properties"]["properties"]
    definitions = _TELEMETRY_SCHEMA["$defs"]
    allowed = set(property_schema["properties"])
    required_fields = set(property_schema.get("required", ()))
    if set(properties) - allowed or not required_fields.issubset(properties):
        raise ValueError("Telemetry properties do not match closed allowlist")
    for name, value in properties.items():
        spec = property_schema["properties"][name]
        if "$ref" in spec:
            ref_name = spec["$ref"].rsplit("/", 1)[-1]
            spec = definitions[ref_name]
        if "anyOf" in spec:
            alternatives = spec["anyOf"]
            if not any(
                (option.get("type") == "null" and value is None)
                or (option.get("type") == "string" and isinstance(value, str)
                    and len(value) >= option.get("minLength", 0))
                for option in alternatives
            ):
                raise ValueError(f"Invalid telemetry property: {name}")
            continue
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(f"Invalid telemetry property: {name}")
        if "const" in spec and value != spec["const"]:
            raise ValueError(f"Invalid telemetry property: {name}")
        expected = spec.get("type")
        if expected == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            raise ValueError(f"Invalid telemetry property: {name}")
        if expected == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)):
            raise ValueError(f"Invalid telemetry property: {name}")
        if expected == "string" and not isinstance(value, str):
            raise ValueError(f"Invalid telemetry property: {name}")
        if expected == "array":
            if not isinstance(value, list):
                raise ValueError(f"Invalid telemetry property: {name}")
            item_schema = spec.get("items", {})
            if any(item_schema.get("enum") and item not in item_schema["enum"] for item in value):
                raise ValueError(f"Invalid telemetry property: {name}")
            if spec.get("uniqueItems") and len(value) != len(set(value)):
                raise ValueError(f"Invalid telemetry property: {name}")
        if isinstance(value, (int, float)) and (value < spec.get("minimum", float("-inf")) or value > spec.get("maximum", float("inf"))):
            raise ValueError(f"Invalid telemetry property: {name}")
        if isinstance(value, str) and len(value) < spec.get("minLength", 0):
            raise ValueError(f"Invalid telemetry property: {name}")
    if event_type in _INVENTORY_FIELDS:
        _validate_inventory_properties(event_type, properties)
    elif _EVENT_PROPERTIES.get(event_type) is None:
        raise ValueError("Unknown telemetry event type")
    # Validate the complete envelope/event properties against the authoritative
    # Draft-07 definition, including patterns, formats, and composition.
    envelope = {
        "eventId": "00000000-0000-4000-8000-000000000001",
        "timestamp": "2026-01-01T00:00:00Z", "sessionId": None,
        "userId": None, "event_type": event_type, "schemaVersion": "1.0",
        "requestId": None, "properties": properties,
    }
    errors = list(_EVENT_VALIDATORS[event_type].iter_errors(envelope))
    if errors:
        raise ValueError("Telemetry event does not match its JSON Schema")


def publish_event(event_type: str, properties: dict, user_id: str | None = None) -> None:
    """Persist event in outbox before optional delivery; never log the payload."""
    _validate_event_properties(event_type, properties)
    event = TelemetryEvent(
        eventId=uuid4(), timestamp=datetime.now(timezone.utc), sessionId=None,
        userId=user_id or None, event_type=event_type, schemaVersion="1.0",
        requestId=None, properties=properties,
    )
    _store_event(event)
    _deliver_pending(limit=10)


def opaque_hash(value: str) -> str:
    """Return a non-reversible stable pseudonym using deployment secret."""
    secret = os.environ.get("TRACKFLOW_TELEMETRY_HASH_KEY")
    if not secret:
        raise RuntimeError(
            "TRACKFLOW_TELEMETRY_HASH_KEY is required for pseudonymous telemetry")
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def _store_event(event: TelemetryEvent) -> bool:
    if database.engine is None:
        raise RuntimeError("Telemetry persistence requires DATABASE_URL")
    with Session(database.engine) as session:
        existing = session.get(TelemetryOutbox, str(event.eventId))
        if existing:
            return False
        session.add(TelemetryOutbox(
            event_id=str(event.eventId), event_type=event.event_type,
            payload_json=event.model_dump_json(),
        ))
        session.commit()
    return True


def _deliver_pending(limit: int = 100) -> int:
    # TELEMETRY_ENDPOINT is the project-level setting. Keep the older name as
    # a backwards-compatible override for existing deployments.
    endpoint = (os.environ.get("TRACKFLOW_TELEMETRY_FORWARD_URL")
                or os.environ.get("TELEMETRY_ENDPOINT"))
    if not endpoint or database.engine is None:
        return 0
    if not _delivery_lock.acquire(blocking=False):
        return 0
    delivered = 0
    try:
        with Session(database.engine) as session:
            now = datetime.now(timezone.utc)
            statement = select(TelemetryOutbox).where(
                TelemetryOutbox.delivery_status == "pending",
                (TelemetryOutbox.next_attempt_at.is_(None) |
                 (TelemetryOutbox.next_attempt_at <= now)),
            ).order_by(TelemetryOutbox.created_at).limit(limit)
            pending = session.exec(statement).all()
            for row in pending:
                row.attempts += 1
                try:
                    response = httpx.post(
                        endpoint, content=row.payload_json,
                        headers={"Content-Type": "application/json"}, timeout=3.0)
                    response.raise_for_status()
                    row.delivery_status = "delivered"
                    row.delivered_at = datetime.now(timezone.utc)
                    row.last_error = None
                    delivered += 1
                except (httpx.HTTPError, ValueError) as error:
                    row.last_error = type(error).__name__
                    if row.attempts >= MAX_DELIVERY_ATTEMPTS:
                        row.delivery_status = "dead_letter"
                        row.next_attempt_at = None
                    else:
                        delay = min(2 ** (row.attempts - 1),
                                    MAX_RETRY_DELAY_SECONDS)
                        row.next_attempt_at = now + timedelta(seconds=delay)
            session.commit()
    finally:
        _delivery_lock.release()
    return delivered


class DeadLetterRetryRequest(BaseModel):
    event_ids: list[str] = Field(min_length=1, max_length=100)

    model_config = ConfigDict(extra="forbid")


@router.get("/admin/telemetry/dead-letters")
def list_dead_letters(_admin: dict = Depends(require_admin)) -> list[dict]:
    if database.engine is None:
        raise HTTPException(
            status_code=503, detail="Telemetry storage unavailable")
    with Session(database.engine) as session:
        rows = session.exec(select(TelemetryOutbox).where(
            TelemetryOutbox.delivery_status == "dead_letter"
        ).order_by(TelemetryOutbox.created_at).limit(500)).all()
        return [{"event_id": row.event_id, "event_type": row.event_type,
                 "attempts": row.attempts, "last_error": row.last_error,
                 "created_at": row.created_at, "next_attempt_at": row.next_attempt_at}
                for row in rows]


@router.post("/admin/telemetry/dead-letters/retry")
def retry_dead_letters(payload: DeadLetterRetryRequest,
                       _admin: dict = Depends(require_admin)) -> dict[str, int]:
    if database.engine is None:
        raise HTTPException(
            status_code=503, detail="Telemetry storage unavailable")
    with Session(database.engine) as session:
        rows = session.exec(select(TelemetryOutbox).where(
            TelemetryOutbox.event_id.in_(payload.event_ids),
            TelemetryOutbox.delivery_status == "dead_letter",
        )).all()
        for row in rows:
            row.delivery_status = "pending"
            row.attempts = 0
            row.last_error = None
            row.next_attempt_at = datetime.now(timezone.utc)
        session.commit()
    _deliver_pending()
    return {"requeued": len(rows)}


def _parse_report_date(value: str | None, parameter: str) -> datetime | None:
    """Parse an ISO-8601 query date and normalize it to UTC."""
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise HTTPException(
            status_code=400, detail=f"{parameter} must be an ISO 8601 datetime"
        ) from error
    if parsed.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail=f"{parameter} must include a timezone (use UTC)",
        )
    return parsed.astimezone(timezone.utc)


@router.get("/telemetry/report")
async def telemetry_report(
    response: Response,
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
) -> dict[str, Any]:
    """Return cached telemetry aggregates for an explicit or default period."""
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = _parse_report_date(start_date, "start_date")
    end = _parse_report_date(end_date, "end_date")
    start = start if start is not None else now - timedelta(days=7)
    end = end if end is not None else now
    if start >= end:
        raise HTTPException(
            status_code=400, detail="start_date must be earlier than end_date"
        )

    cache_key = (start, end)
    now_monotonic = time.monotonic()
    with _report_cache_lock:
        cached = _report_cache.get(cache_key)
        if cached is not None and now_monotonic - cached[0] < _REPORT_CACHE_TTL_SECONDS:
            response.headers["X-Telemetry-Cache"] = "HIT"
            return cached[1]

    try:
        metrics = await run_in_threadpool(
            _calculate_telemetry_metrics, start, end)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503, detail="Telemetry report unavailable") from error
    result = {
        "period": {"from": start.isoformat(), "to": end.isoformat()},
        "metrics": metrics,
    }
    with _report_cache_lock:
        _report_cache[cache_key] = (time.monotonic(), result)
    response.headers["X-Telemetry-Cache"] = "MISS"
    return result


def _calculate_telemetry_metrics(
    start: datetime, end: datetime
) -> dict[str, list[dict[str, Any]]]:
    """Run synchronous database/Pandas aggregations outside the event loop."""
    return {
        "events_per_day": telemetry_analysis.events_per_day(start, end),
        "technical_events_by_type": telemetry_analysis.technical_events_by_type(start, end),
        "web_vitals_summary_by_metric": telemetry_analysis.web_vitals_summary_by_metric(start, end),
    }


class TelemetryEventBatch(BaseModel):
    """A batch of raw events submitted to the telemetry intake."""

    events: list[Any]

    model_config = ConfigDict(extra="forbid")


class TelemetryEventBatchResponse(BaseModel):
    received: int
    stored: int
    rejected: int


def _bulk_insert_telemetry_events(
    events: list[TelemetryEvent], engine: Engine
) -> int:
    if not events:
        return 0

    dialect = engine.dialect.name
    if dialect == "postgresql":
        table_name = "public.telemetry_events"
        event_id_cast = "CAST(:event_id_{index} AS UUID)"
        timestamp_cast = "CAST(:timestamp_{index} AS TIMESTAMPTZ)"
        tags_cast = "CAST(:tags_{index} AS JSONB)"
    elif dialect == "sqlite":
        table_name = "telemetry_events"
        event_id_cast = ":event_id_{index}"
        timestamp_cast = ":timestamp_{index}"
        tags_cast = ":tags_{index}"
    else:
        raise RuntimeError("Telemetry event storage requires PostgreSQL")

    values: list[str] = []
    parameters: dict[str, str | None] = {}
    for index, event in enumerate(events):
        event_id_parameter = f"event_id_{index}"
        timestamp_parameter = f"timestamp_{index}"
        tags_parameter = f"tags_{index}"
        values.append(
            "("
            f"{event_id_cast.format(index=index)}, "
            f":event_type_{index}, "
            f"{timestamp_cast.format(index=index)}, "
            f":service_{index}, "
            f":schema_version_{index}, "
            f":session_id_{index}, "
            f":user_id_{index}, "
            f"{tags_cast.format(index=index)}"
            ")"
        )
        parameters.update({
            event_id_parameter: str(event.eventId),
            f"event_type_{index}": event.event_type,
            timestamp_parameter: event.timestamp.isoformat(),
            f"service_{index}": "trackflow-api",
            f"schema_version_{index}": event.schemaVersion,
            f"session_id_{index}": event.sessionId,
            f"user_id_{index}": event.userId,
            tags_parameter: json.dumps(
                event.properties, separators=(",", ":"), ensure_ascii=False),
        })

    statement = text(
        "INSERT INTO "
        f"{table_name} "
        "(event_id, event_type, timestamp, service, schema_version, "
        "session_id, user_id, tags) VALUES "
        f"{', '.join(values)} ON CONFLICT (event_id) DO NOTHING"
    )
    with Session(engine) as session:
        result = session.execute(statement, parameters)
        session.commit()
        return max(result.rowcount or 0, 0)


@router.post("/telemetry/events", response_model=TelemetryEventBatchResponse)
def receive_telemetry_events(batch: TelemetryEventBatch) -> dict[str, int]:
    received = len(batch.events)
    rejected = 0
    valid_events: list[TelemetryEvent] = []
    for item in batch.events:
        try:
            event = TelemetryEvent.model_validate(item)
        except ValidationError:
            rejected += 1
            continue
        try:
            _validate_event_properties(event.event_type, event.properties)
        except (TypeError, ValueError):
            rejected += 1
            continue
        valid_events.append(event)

    stored = 0
    if valid_events:
        engine = database.engine
        if engine is None:
            raise HTTPException(
                status_code=503, detail="Telemetry storage unavailable")
        try:
            stored = _bulk_insert_telemetry_events(valid_events, engine)
        except SQLAlchemyError:
            logger.warning("Failed to persist telemetry batch")
            raise HTTPException(
                status_code=503, detail="Telemetry persistence failed")
        except RuntimeError as error:
            logger.error("Telemetry storage is not using a supported database")
            raise HTTPException(
                status_code=503, detail="Telemetry storage unavailable") from error

    return {
        "received": received,
        "stored": stored,
        "rejected": rejected,
    }
