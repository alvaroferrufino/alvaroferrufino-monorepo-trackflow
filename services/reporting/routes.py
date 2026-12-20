"""Read-only report access and manually triggered business pipeline runs."""
from datetime import date
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query, Request

from services.api import database
from data.pipelines.pipeline import (
    get_latest_run,
    get_weekly_report,
    trigger_weekly_run,
)

router = APIRouter(prefix="/reporting", tags=["reporting"])


def _engine():
    if database.engine is None:
        raise HTTPException(
            status_code=503, detail="Reporting database unavailable")
    return database.engine


@router.get("/weekly-warehouse-client-performance")
def weekly_performance(week_start: date | None = Query(default=None)) -> dict[str, Any]:
    try:
        return get_weekly_report(_engine(), week_start)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="Reporting query unavailable") from error


@router.get("/pipeline-runs/latest")
def latest_pipeline_run() -> dict[str, Any] | None:
    try:
        return get_latest_run(_engine())
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="Pipeline run state unavailable") from error


@router.post("/pipeline-runs", status_code=202)
def trigger_pipeline_run(
    request: Request,
    idempotency_key: str | None = Header(
        default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    # The weekly aggregate upsert is the durable idempotency mechanism; the
    # header is echoed for client correlation and duplicate-request retries.
    try:
        result = trigger_weekly_run(
            _engine(), idempotency_key=idempotency_key or request.headers.get("X-Request-ID"))
        if idempotency_key:
            result["idempotency_key"] = idempotency_key
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        status = 409 if "already running" in str(error) else 503
        raise HTTPException(status_code=status, detail=str(error)) from error
