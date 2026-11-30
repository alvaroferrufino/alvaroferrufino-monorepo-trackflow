"""Shared incident-manager contracts, validation, and historical CSV mapping.

The historical CSV parser remains owned by ``packages.incident_analyzer``;
this module adapts only its valid rows to the incident-manager model.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Mapping, TypedDict

from packages.incident_analyzer.parser import parse_incidents

BRANCH_LABELS = {
    "central": "Central",
    "la_warehouse": "Los Ángeles — Almacén",
    "la_office": "Los Ángeles — Oficina",
    "zaragoza_warehouse": "Zaragoza — Almacén",
    "zaragoza_office": "Zaragoza — Oficina",
}
BRANCHES = tuple(BRANCH_LABELS)
CATEGORIES = (
    "lost_parcel", "delivery_failure", "inventory_discrepancy", "carrier_issue",
    "returns_issue", "warehouse_incident", "system_failure", "client_complaint", "other",
)
STATUSES = ("open", "in_progress", "resolved", "discarded")
ORIGINS = ("customer", "branch", "internal")
VALID_TRANSITIONS = {
    "open": frozenset({"in_progress", "discarded"}),
    "in_progress": frozenset({"resolved", "discarded"}),
    "resolved": frozenset(),
    "discarded": frozenset(),
}


class IncidentRecord(TypedDict):
    title: str
    description: str
    branch: str
    category: str
    status: str
    origin: str
    created_at: str
    updated_at: str


class IncidentValidationError(ValueError):
    """Raised when an incident is missing required data or has invalid values."""


def validate_incident(data: Mapping[str, object]) -> IncidentRecord:
    """Validate and normalize the required incident fields; reject extra fields."""
    required = ("title", "description", "branch",
                "category", "status", "origin")
    missing = [key for key in required if key not in data]
    if missing:
        raise IncidentValidationError(
            f"Missing required fields: {', '.join(missing)}")
    extra = set(data) - set(required) - {"created_at", "updated_at"}
    if extra:
        raise IncidentValidationError(
            f"Unsupported fields: {', '.join(sorted(extra))}")

    normalized: dict[str, object] = dict(data)
    for key in required:
        value = normalized[key]
        if not isinstance(value, str) or not value.strip():
            raise IncidentValidationError(f"{key} is required")
        normalized[key] = value.strip()
    for field, allowed in (("branch", BRANCHES), ("category", CATEGORIES),
                           ("status", STATUSES), ("origin", ORIGINS)):
        if normalized[field] not in allowed:
            raise IncidentValidationError(
                f"Invalid {field}: {normalized[field]}")
    return normalized  # type: ignore[return-value]


def is_valid_status_transition(current: str, target: str) -> bool:
    """Return whether the requested lifecycle transition is permitted."""
    return current in VALID_TRANSITIONS and target in VALID_TRANSITIONS[current]


def validate_status_transition(current: str, target: str) -> None:
    """Raise IncidentValidationError unless the lifecycle transition is valid."""
    if current not in STATUSES or target not in STATUSES:
        raise IncidentValidationError("Invalid current or target status")
    if not is_valid_status_transition(current, target):
        raise IncidentValidationError(
            f"Invalid status transition: {current} -> {target}")


_STATUS_MAP = {"OPEN": "open", "CLOSED": "resolved", "DISCARDED": "discarded"}
_CATEGORY_MAP = {
    "LOST_PARCEL": "lost_parcel",
    "DELAYED_DELIVERY": "carrier_issue",
    "WRONG_ADDRESS": "delivery_failure",
    "RETURN_REQUEST": "returns_issue",
    "DAMAGE": "carrier_issue",
}
_BRANCH_MAP = {"US": "la_office", "ES": "zaragoza_office"}


@dataclass(frozen=True)
class HistoricalImport:
    """Mapped valid rows plus counts for rows rejected or skipped as duplicates."""

    incidents: list[IncidentRecord]
    invalid_rows: int
    errors: dict[str, int]
    duplicate_rows: int
    source_incident_ids: list[str]


def import_historical_csv(
    path: str | Path,
    existing_incident_ids: Iterable[str] = (),
) -> HistoricalImport:
    """Validate legacy rows and map them to manager records.

    ``incident_id`` is retained only in a local deduplication set and never
    appears in returned records. Existing invalid-row accounting comes directly
    from the legacy parser; empty mapped titles and duplicate IDs add rejects.
    """
    parsed = parse_incidents(path)
    seen = set(existing_incident_ids)
    incidents: list[IncidentRecord] = []
    source_incident_ids: list[str] = []
    errors = dict(parsed.errors)
    invalid_rows = parsed.invalid_rows
    duplicate_rows = 0

    for row in parsed.incidents:
        if row.incident_id in seen:
            duplicate_rows += 1
            continue
        seen.add(row.incident_id)
        title = row.description[:120].strip()
        if not title:
            invalid_rows += 1
            errors["empty_title"] = errors.get("empty_title", 0) + 1
            continue
        # The parser validates the date as a calendar date; midnight is explicitly UTC.
        created_at = datetime.strptime(row.date, "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        ).isoformat().replace("+00:00", "Z")
        record = validate_incident({
            "title": title,
            "description": row.description,
            "branch": _BRANCH_MAP[row.country],
            "category": _CATEGORY_MAP[row.category],
            "status": _STATUS_MAP[row.status],
            "origin": "customer",
            "created_at": created_at,
            "updated_at": created_at,
        })
        incidents.append(record)
        source_incident_ids.append(row.incident_id)

    return HistoricalImport(
        incidents, invalid_rows, errors, duplicate_rows, source_incident_ids
    )
