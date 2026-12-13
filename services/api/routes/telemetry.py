"""Telemetry intake endpoint (stub; no forwarding or persistence yet)."""

import logging

from fastapi import APIRouter
from pydantic import BaseModel

from ..telemetry_models import TelemetryEvent

logger = logging.getLogger(__name__)
router = APIRouter(tags=["telemetry"])


class TelemetryEventBatch(BaseModel):
    """A batch of validated events submitted to the telemetry intake."""

    events: list[TelemetryEvent]


class TelemetryEventBatchResponse(BaseModel):
    received: int


@router.post("/telemetry/events", response_model=TelemetryEventBatchResponse)
def receive_telemetry_events(batch: TelemetryEventBatch) -> dict[str, int]:
    logger.info("Received telemetry batch: %d events", len(batch.events))
    for event in batch.events:
        logger.info("Received telemetry event_type=%s", event.event_type)
    return {"received": len(batch.events)}
