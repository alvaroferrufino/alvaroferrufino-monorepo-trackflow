"""Authenticated incident-manager API routes."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, ConfigDict, ValidationError
from tinydb import Query as TinyQuery

from packages.shared.incidents import (
    BRANCHES, CATEGORIES, ORIGINS, STATUSES, IncidentValidationError,
    validate_incident, validate_status_transition,
)
from ..auth import get_current_user
from ..incident_models import Incident
from ..incidents_database import incidents_table
from ..response_cache import TTLCache


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


async def incident_auth_dependency(token: str | None = Depends(oauth2_scheme)):
    """Keep manager routes usable in explicitly local development mode.

    Authentication remains mandatory by default; only TRACKFLOW_AUTH_REQUIRED=false
    opts a local developer out. Never enable this in production deployments.
    """
    import os

    if os.environ.get("TRACKFLOW_AUTH_REQUIRED", "true").strip().lower() in {"0", "false", "no"}:
        return None
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated",
                            headers={"WWW-Authenticate": "Bearer"})
    return await get_current_user(token)


router = APIRouter(prefix="/api/incidents", tags=["incident-manager"],
                   dependencies=[Depends(incident_auth_dependency)])
incident_summary_cache = TTLCache(ttl_seconds=30)


class IncidentCreateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    branch: str | None = None
    category: str | None = None
    status: str | None = None
    origin: str | None = None

    model_config = ConfigDict(extra="allow")


class IncidentStatusUpdate(BaseModel):
    status: str | None = None

    model_config = ConfigDict(extra="allow")


class IncidentResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    status: str
    origin: str
    branch: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(extra="ignore")


class IncidentSummaryResponse(BaseModel):
    total: int
    status: dict[str, int]
    category: dict[str, int]
    origin: dict[str, int]
    branch: dict[str, int]


class IncidentAnalysisSummary(BaseModel):
    total: int
    valid: int
    invalid: int


class IncidentAnalysisResponse(BaseModel):
    analysis_id: str
    summary: IncidentAnalysisSummary
    errors: dict[str, int]
    categories: dict[str, int]
    statuses: dict[str, int]
    closed_satisfaction_average: float | None


def _incident(document: Any) -> dict:
    return dict(document)


def _bad_field(field: str, message: str) -> HTTPException:
    return HTTPException(status_code=400, detail={"field": field, "message": message})


@router.post("", response_model=IncidentResponse, status_code=201)
def create_incident(payload: IncidentCreateRequest) -> dict:
    try:
        payload_data = payload.model_dump(exclude_unset=True)
        unsupported = set(
            payload_data) - {"title", "description", "branch", "category", "status", "origin"}
        if unsupported:
            raise _bad_field(sorted(unsupported)[0], "Unsupported field")
        if any(payload_data.get(field) is None for field in ("title", "description", "branch", "category", "origin")):
            missing = next(field for field in ("title", "description", "branch",
                           "category", "origin") if payload_data.get(field) is None)
            raise _bad_field(missing, "Field required")
        requested_status = payload_data.get("status", "open")
        if requested_status != "open":
            raise _bad_field("status", "New incidents must start as open")
        supplied = {**payload_data, "status": "open"}
        validated = validate_incident(supplied)
        # Manager-created records get server timestamps and IDs, not caller-supplied ones.
        model = Incident(**{key: validated[key] for key in
                            ("title", "description", "branch", "category", "status", "origin")})
    except HTTPException:
        raise
    except IncidentValidationError as error:
        message = str(error)
        if message.startswith("Missing required fields:"):
            field = message.split(":", 1)[1].strip().split(",", 1)[0]
        elif message.startswith("Invalid "):
            field = message.split(":", 1)[0].split(" ", 1)[1]
        else:
            field = message.split(" ", 1)[0]
        raise _bad_field(field, message) from error
    except ValidationError as error:
        item = error.errors()[0]
        field = str(item["loc"][0]) if item.get("loc") else "incident"
        raise _bad_field(field, str(item["msg"])) from error
    table = incidents_table()
    record = model.model_dump(mode="json")
    table.insert(record)
    incident_summary_cache.invalidate()
    return record


@router.get("/summary", response_model=IncidentSummaryResponse)
def incident_summary() -> dict[str, Any]:
    def calculate_summary():
        table = incidents_table()
        result = {
            "total": len(table),
            "status": dict.fromkeys(STATUSES, 0),
            "category": dict.fromkeys(CATEGORIES, 0),
            "origin": dict.fromkeys(ORIGINS, 0),
            "branch": dict.fromkeys(BRANCHES, 0),
        }
        for item in table.all():
            for field in ("status", "category", "origin", "branch"):
                value = item.get(field)
                if value in result[field]:
                    result[field][value] += 1
        return result

    result, _hit = incident_summary_cache.get_or_set("all", calculate_summary)
    return result


@router.get("", response_model=list[IncidentResponse])
def list_incidents(
    status: str | None = None,
    origin: str | None = None,
    branch: str | None = None,
    category: str | None = None,
) -> list[dict]:
    filters = {key: value for key, value in {
        "status": status, "origin": origin, "branch": branch, "category": category,
    }.items() if value is not None}
    return [item for item in incidents_table().all()
            if all(item.get(key) == value for key, value in filters.items())]


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(incident_id: str) -> dict:
    item = incidents_table().get(TinyQuery().id == incident_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _incident(item)


@router.patch("/{incident_id}/status", response_model=IncidentResponse)
def update_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdate,
) -> dict:
    table = incidents_table()
    item = table.get(TinyQuery().id == incident_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    supplied = payload.model_dump(exclude_unset=True)
    unsupported = set(supplied) - {"status"}
    if unsupported:
        raise _bad_field(sorted(unsupported)[0], "Unsupported field")
    target = supplied.get("status")
    if not isinstance(target, str) or not target:
        raise _bad_field("status", "status is required")
    try:
        validate_status_transition(item.get("status", ""), target)
    except IncidentValidationError as error:
        raise _bad_field("status", str(error)) from error
    updated_at = datetime.now(timezone.utc).isoformat()
    table.update({"status": target, "updated_at": updated_at},
                 doc_ids=[item.doc_id])
    incident_summary_cache.invalidate()
    updated = table.get(doc_id=item.doc_id)
    return _incident(updated)
