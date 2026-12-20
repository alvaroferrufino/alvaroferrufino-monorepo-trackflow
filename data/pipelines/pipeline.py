"""Prefect entrypoint for the weekly warehouse/client performance pipeline.

Run with ``uv run python data/pipelines/pipeline.py``. Optional CLI arguments
are UTC week boundaries (ISO-8601), start and exclusive end.
"""
from __future__ import annotations
import argparse
import logging
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from prefect import flow, task
from prefect.cache_policies import NO_CACHE
from prefect.tasks import task_input_hash

# Support direct execution by file path, where Python otherwise puts only
# data/pipelines on sys.path. Keep local imports after this adjustment.
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))


def _core():
    from data.pipelines import weekly_warehouse_client_performance as module
    return module


logger = logging.getLogger(__name__)


@task(name="extract_telemetry_events", retries=2, retry_delay_seconds=5,
      cache_policy=NO_CACHE)
def extract_task(engine: Any, window_start: datetime, window_end: datetime) -> list[dict[str, Any]]:
    # Five seconds is a short bounded retry for transient DB/network errors;
    # the core runner also replays the full week and applies bounded backoff.
    return _core().extract_telemetry_events(engine, window_start, window_end)


@task(
    name="validate_and_transform_events",
    cache_key_fn=task_input_hash,
    cache_expiration=timedelta(hours=1),
)
def transform_task(events: list[dict[str, Any]]):
    # The content-derived input hash makes only identical extracted batches
    # reusable; a one-hour expiration avoids duplicate CPU work while limiting
    # how long cached results can remain stale.
    return _core().validate_and_transform_events(events)


@task(name="report_pipeline_diagnostics")
def diagnostics_task(transformed: tuple[list[dict[str, Any]], int, int]) -> dict[str, int]:
    rows, rejected, duplicate_ids = transformed
    logger.info("Pipeline preflight: rows=%s rejected=%s duplicate_ids=%s",
                len(rows), rejected, duplicate_ids)
    return {"rows": len(rows), "rejected_rows": rejected,
            "duplicate_event_ids": duplicate_ids}


@flow(name="weekly_warehouse_client_performance_flow")
def weekly_warehouse_client_performance_flow(
    engine: Any,
    window_start: datetime | None = None,
    window_end: datetime | None = None,
    *,
    trigger_type: str = "manual",
    request_id: str | None = None,
    retries: int = 3,
) -> dict[str, Any]:
    """Orchestrate preflight tasks and delegate audited atomic load to core."""
    if window_start is None and window_end is None:
        window_start, window_end = _core().most_recent_closed_week()
    if window_start is None or window_end is None:
        raise ValueError("Both window boundaries are required")

    events = extract_task(engine, window_start, window_end)
    transformed = transform_task(events)
    # Diagnostics are non-critical: record their state, but a diagnostics
    # failure must not prevent the audited report load from completing.
    diagnostic_state = diagnostics_task(transformed, return_state=True)
    if diagnostic_state.is_failed():
        logger.warning(
            "Optional diagnostics task failed; continuing with load")

    result = _core().run_weekly_pipeline(
        engine, window_start, window_end, trigger_type=trigger_type,
        request_id=request_id, retries=retries,
    )
    result["preflight"] = diagnostic_state.result(
    ) if diagnostic_state.is_completed() else None
    return result


# Public callables consumed by services/reporting/routes.py.
def get_weekly_report(engine: Any, week_start: date | None = None):
    return _core().get_weekly_warehouse_client_performance(engine, week_start)


def get_latest_run(engine: Any):
    return _core().get_latest_pipeline_run(engine)


def trigger_weekly_run(
    engine: Any, *, window_start: datetime | None = None,
    window_end: datetime | None = None, idempotency_key: str | None = None,
):
    return weekly_warehouse_client_performance_flow(
        engine, window_start, window_end,
        trigger_type="manual", request_id=idempotency_key,
    )


def _parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise argparse.ArgumentTypeError("timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("window_start", nargs="?", type=_parse_utc)
    parser.add_argument("window_end", nargs="?", type=_parse_utc)
    args = parser.parse_args()
    if (args.window_start is None) != (args.window_end is None):
        parser.error(
            "provide both UTC window_start and window_end, or neither")
    from services.api.database import engine
    if engine is None:
        raise SystemExit(
            "DATABASE_URL is required to execute the reporting pipeline")
    result = weekly_warehouse_client_performance_flow(
        engine, args.window_start, args.window_end, trigger_type="scheduled")
    print(result)


if __name__ == "__main__":
    main()
