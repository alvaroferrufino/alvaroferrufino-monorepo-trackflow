"""Authenticated incident-manager API routes."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import ValidationError
from tinydb import Query as TinyQuery

from packages.shared.incidents import (
    BRANCHES, CATEGORIES, ORIGINS, STATUSES, IncidentValidationError,
    validate_incident, validate_status_transition,
)
from ..auth import get_current_user
from ..incident_models import Incident
from ..incidents_database import incidents_table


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


def _incident(document: Any) -> dict:
    return dict(document)


def _bad_field(field: str, message: str) -> HTTPException:
    return HTTPException(status_code=400, detail={"field": field, "message": message})


@router.post("", status_code=201)
def create_incident(payload: dict[str, Any] = Body(default_factory=dict)) -> dict:
    try:
        allowed = {"title", "description", "branch",
                   "category", "status", "origin"}
        extra = set(payload) - allowed
        if extra:
            key = sorted(extra)[0]
            raise _bad_field(key, f"Unsupported field: {key}")
        requested_status = payload.get("status", "open")
        if requested_status != "open":
            raise _bad_field("status", "New incidents must start as open")
        supplied = {**payload, "status": "open"}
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
    return record


@router.get("/summary")
def incident_summary() -> dict[str, Any]:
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


@router.get("")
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


@router.get("/{incident_id}")
def get_incident(incident_id: str) -> dict:
    item = incidents_table().get(TinyQuery().id == incident_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _incident(item)


@router.patch("/{incident_id}/status")
def update_incident_status(
    incident_id: str,
    payload: dict[str, Any] = Body(default_factory=dict),
) -> dict:
    table = incidents_table()
    item = table.get(TinyQuery().id == incident_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    target = payload.get("status")
    if not isinstance(target, str) or not target:
        raise _bad_field("status", "status is required")
    try:
        validate_status_transition(item.get("status", ""), target)
    except IncidentValidationError as error:
        raise _bad_field("status", str(error)) from error
    updated_at = datetime.now(timezone.utc).isoformat()
    table.update({"status": target, "updated_at": updated_at},
                 doc_ids=[item.doc_id])
    updated = table.get(doc_id=item.doc_id)
    return _incident(updated)
