"""Pydantic contracts for TrackFlow telemetry events."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlmodel import Field as SQLField, SQLModel


class TelemetryEvent(BaseModel):
    """Standard telemetry envelope shared by ingestion and future producers."""

    model_config = ConfigDict(extra="forbid")

    eventId: UUID
    timestamp: datetime
    sessionId: str | None = None
    userId: str | None = None
    event_type: str = Field(pattern=r"^[a-z][a-z0-9]*(_[a-z0-9]+)+$")
    schemaVersion: str = Field(pattern=r"^[0-9]+\.[0-9]+$")
    requestId: str | None = None
    properties: dict[str, Any]

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)


class TelemetryOutbox(SQLModel, table=True):
    """Durable telemetry event queue; payload contains only validated envelopes."""

    event_id: str = SQLField(primary_key=True)
    event_type: str = SQLField(index=True)
    payload_json: str
    delivery_status: str = SQLField(default="pending", index=True)
    attempts: int = 0
    last_error: str | None = None
    next_attempt_at: datetime | None = SQLField(
        default_factory=lambda: datetime.now(timezone.utc), index=True)
    created_at: datetime = SQLField(
        default_factory=lambda: datetime.now(timezone.utc))
    delivered_at: datetime | None = None
