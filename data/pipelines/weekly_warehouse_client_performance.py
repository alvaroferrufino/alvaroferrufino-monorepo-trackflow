"""Weekly warehouse/client business-performance pipeline.

The telemetry source is queried read-only. Reporting writes are isolated in
its own schema and replay complete windows so late events are reconciled.
"""
from __future__ import annotations
from prefect import flow, task

import json
import logging
import time
from collections import defaultdict
from datetime import date, datetime, time as datetime_time, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

try:
    from sqlalchemy import text
    from sqlalchemy.engine import Engine
except ImportError:  # Aggregation tests and offline transformations need no DB driver.
    text = None
    Engine = Any

logger = logging.getLogger(__name__)
PIPELINE_NAME = "weekly_warehouse_client_performance"
EVENT_TYPES = (
    "inbound_order_created",
    "outbound_order_created",
    "stock_threshold_triggered",
    "inventory_discrepancy_detected",
)
WAREHOUSES = {"los_angeles", "zaragoza"}


@task(name="extract_telemetry_events")
def extract_telemetry_events_task(engine: Engine, window_start: datetime,
                                  window_end: datetime) -> list[dict[str, Any]]:
    return extract_telemetry_events(engine, window_start, window_end)


@task(name="validate_and_transform_events")
def validate_and_transform_events_task(events: list[dict[str, Any]]):
    return validate_and_transform_events(events)


def _week_window(week_start: date) -> tuple[datetime, datetime]:
    if week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday")
    start = datetime.combine(week_start, datetime_time.min, timezone.utc)
    return start, start + timedelta(days=7)


def most_recent_closed_week(now: datetime | None = None) -> tuple[datetime, datetime]:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    current_monday = now.astimezone(timezone.utc).date(
    ) - timedelta(days=now.astimezone(timezone.utc).weekday())
    return _week_window(current_monday - timedelta(days=7))


def validate_and_transform_events(events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int, int]:
    """Deduplicate and aggregate valid source records; return rows, rejected, duplicate count."""
    seen: set[str] = set()
    aggregates: dict[tuple[str, str, date], dict[str, int]] = defaultdict(
        lambda: {"inbound_units_count": 0, "outbound_orders_count": 0,
                 "stockout_events_count": 0, "discrepancy_events_count": 0}
    )
    rejected = duplicates = 0
    for event in events:
        raw_event_id = event.get("event_id")
        if raw_event_id is None or str(raw_event_id) == "":
            rejected += 1
            continue
        event_id = str(raw_event_id)
        if event_id in seen:
            duplicates += 1
            continue
        seen.add(event_id)
        event_type = event.get("event_type")
        timestamp = event.get("timestamp")
        tags = event.get("tags")
        if event_type not in EVENT_TYPES or not isinstance(timestamp, datetime) or not isinstance(tags, dict):
            rejected += 1
            continue
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        timestamp = timestamp.astimezone(timezone.utc)
        warehouse, client_id = tags.get("warehouse"), tags.get("client_id")
        if (warehouse not in WAREHOUSES or not isinstance(client_id, str)
                or not client_id.strip() or warehouse is None):
            rejected += 1
            continue
        key = (warehouse, client_id, timestamp.date() -
               timedelta(days=timestamp.weekday()))
        quantity = tags.get(
            "quantity") if event_type == "inbound_order_created" else None
        if event_type == "inbound_order_created" and (
            isinstance(quantity, bool) or not isinstance(
                quantity, int) or quantity < 0
        ):
            rejected += 1
            continue
        counts = aggregates[key]
        if event_type == "inbound_order_created":
            counts["inbound_units_count"] += quantity
        elif event_type == "outbound_order_created":
            counts["outbound_orders_count"] += 1
        elif event_type == "stock_threshold_triggered":
            counts["stockout_events_count"] += 1
        else:
            counts["discrepancy_events_count"] += 1
    rows = []
    for (warehouse, client_id, week_start), counts in aggregates.items():
        outbound = counts["outbound_orders_count"]
        rows.append({"warehouse": warehouse, "client_id": client_id,
                     "week_start": week_start, **counts,
                     "discrepancy_rate": Decimal(counts["discrepancy_events_count"]) / outbound if outbound else Decimal(0)})
    rows.sort(key=lambda row: (row["week_start"],
              row["warehouse"], row["client_id"]))
    return rows, rejected, duplicates


def extract_telemetry_events(engine: Engine, window_start: datetime, window_end: datetime) -> list[dict[str, Any]]:
    """Read a bounded event-time window; never mutate the telemetry source."""
    if text is None:
        raise RuntimeError(
            "SQLAlchemy is required to access reporting storage")
    statement = text("""SELECT event_id, event_type, timestamp, tags
        FROM public.telemetry_events
        WHERE event_type = ANY(:event_types)
          AND timestamp >= :window_start AND timestamp < :window_end
        ORDER BY timestamp, event_id""")
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(statement, {
            "event_types": list(EVENT_TYPES), "window_start": window_start,
            "window_end": window_end,
        }).mappings().all()]


def _ensure_reporting_schema(engine: Engine) -> None:
    """Create reporting objects for deployments without a migration runner."""
    if text is None:
        raise RuntimeError(
            "SQLAlchemy is required to access reporting storage")
    ddl = """CREATE SCHEMA IF NOT EXISTS reporting;
    CREATE TABLE IF NOT EXISTS reporting.weekly_warehouse_client_performance (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(), warehouse TEXT NOT NULL,
      client_id TEXT NOT NULL, week_start DATE NOT NULL,
      inbound_units_count INTEGER NOT NULL DEFAULT 0 CHECK (inbound_units_count >= 0),
      outbound_orders_count INTEGER NOT NULL DEFAULT 0 CHECK (outbound_orders_count >= 0),
      stockout_events_count INTEGER NOT NULL DEFAULT 0 CHECK (stockout_events_count >= 0),
      discrepancy_events_count INTEGER NOT NULL DEFAULT 0 CHECK (discrepancy_events_count >= 0),
      discrepancy_rate NUMERIC NOT NULL DEFAULT 0 CHECK (discrepancy_rate >= 0),
      computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      CONSTRAINT uq_weekly_warehouse_client UNIQUE (warehouse, client_id, week_start),
      CHECK (warehouse IN ('los_angeles', 'zaragoza'))
    );
    CREATE TABLE IF NOT EXISTS reporting.pipeline_runs (
      run_id UUID PRIMARY KEY, pipeline_name TEXT NOT NULL, status TEXT NOT NULL,
      trigger_type TEXT NOT NULL, started_at TIMESTAMPTZ NOT NULL,
      finished_at TIMESTAMPTZ, window_start TIMESTAMPTZ NOT NULL,
      window_end TIMESTAMPTZ NOT NULL, source_event_count BIGINT NOT NULL DEFAULT 0,
      output_row_count BIGINT NOT NULL DEFAULT 0, checkpoint JSONB,
      request_id TEXT, error_summary TEXT
    )"""
    with engine.begin() as connection:
        for statement in ddl.split(";"):
            if statement.strip():
                connection.execute(text(statement))


def run_weekly_pipeline(engine: Engine, window_start: datetime | None = None,
                        window_end: datetime | None = None, *, trigger_type: str = "manual",
                        request_id: str | None = None, retries: int = 3) -> dict[str, Any]:
    """Run an idempotent complete-window recomputation and persist audit state."""
    if window_start is None and window_end is None:
        window_start, window_end = most_recent_closed_week()
    if window_start is None or window_end is None or window_start.tzinfo is None or window_end.tzinfo is None or window_start >= window_end:
        raise ValueError("A valid timezone-aware half-open window is required")
    window_start, window_end = window_start.astimezone(
        timezone.utc), window_end.astimezone(timezone.utc)
    if (window_start.weekday() != 0 or window_start.time() != datetime_time.min
            or window_end != window_start + timedelta(days=7)):
        raise ValueError("Pipeline windows must cover complete UTC ISO weeks")
    _ensure_reporting_schema(engine)
    if request_id:
        with engine.connect() as connection:
            previous = connection.execute(text("""SELECT run_id,status,source_event_count,
              output_row_count,window_start,window_end FROM reporting.pipeline_runs
              WHERE pipeline_name=:name AND request_id=:request
              ORDER BY started_at DESC LIMIT 1"""), {
                "name": PIPELINE_NAME, "request": request_id,
            }).mappings().first()
        if previous:
            if previous["status"] == "Running":
                raise RuntimeError("Pipeline run is already running")
            if previous["status"] == "Completed":
                return {**dict(previous), "status": "Completed", "deduplicated": True}
    run_id = uuid4()
    started = datetime.now(timezone.utc)
    run_started_monotonic = time.monotonic()
    with engine.begin() as connection:
        connection.execute(text("""INSERT INTO reporting.pipeline_runs
          (run_id,pipeline_name,status,trigger_type,started_at,window_start,window_end,request_id,checkpoint)
          VALUES (:id,:name,'Running',:trigger,:started,:start,:end,:request,
                  CAST(:checkpoint AS jsonb))"""), {
            "id": run_id, "name": PIPELINE_NAME, "trigger": trigger_type,
            "started": started, "start": window_start, "end": window_end,
            "request": request_id, "checkpoint": json.dumps({"phase": "extract"}),
        })
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            lock_key = int.from_bytes(
                b"weekly-warehouse-client"[:8].ljust(8, b"\0"), "big", signed=True)
            with engine.connect() as lock_connection:
                acquired = lock_connection.execute(text("SELECT pg_try_advisory_lock(:key)"), {
                                                   "key": lock_key}).scalar()
                if not acquired:
                    raise RuntimeError("Pipeline window is already running")
                try:
                    events = extract_telemetry_events(
                        engine, window_start, window_end)
                    rows, rejected, duplicates = validate_and_transform_events(
                        events)
                    with engine.begin() as connection:
                        for row in rows:
                            connection.execute(text("""INSERT INTO reporting.weekly_warehouse_client_performance
                              (warehouse,client_id,week_start,inbound_units_count,outbound_orders_count,
                               stockout_events_count,discrepancy_events_count,discrepancy_rate,computed_at)
                              VALUES (:warehouse,:client_id,:week_start,:inbound_units_count,:outbound_orders_count,
                               :stockout_events_count,:discrepancy_events_count,:discrepancy_rate,now())
                              ON CONFLICT (warehouse,client_id,week_start) DO UPDATE SET
                               inbound_units_count=EXCLUDED.inbound_units_count,
                               outbound_orders_count=EXCLUDED.outbound_orders_count,
                               stockout_events_count=EXCLUDED.stockout_events_count,
                               discrepancy_events_count=EXCLUDED.discrepancy_events_count,
                               discrepancy_rate=EXCLUDED.discrepancy_rate,computed_at=now()"""), row)
                        connection.execute(text("""UPDATE reporting.pipeline_runs SET status='Completed',
                          finished_at=now(),source_event_count=:source,output_row_count=:output,
                          checkpoint=CAST(:checkpoint AS jsonb) WHERE run_id=:id"""), {
                            "source": len(events), "output": len(rows), "id": run_id,
                            "checkpoint": json.dumps({"phase": "complete", "window_replayed": True,
                                                      "rejected_rows": rejected, "duplicate_event_ids": duplicates}),
                        })
                    return {"run_id": run_id, "status": "Completed", "source_event_count": len(events),
                            "output_row_count": len(rows), "rejected_rows": rejected,
                            "duplicate_event_ids": duplicates, "window_start": window_start,
                            "window_end": window_end, "duration_seconds": time.monotonic() - run_started_monotonic}
                finally:
                    lock_connection.execute(
                        text("SELECT pg_advisory_unlock(:key)"), {"key": lock_key})
        except Exception as error:
            last_error = error
            if attempt + 1 < retries:
                time.sleep(min(2 ** attempt, 8))
    with engine.begin() as connection:
        connection.execute(text("""UPDATE reporting.pipeline_runs SET status='Failed',finished_at=now(),
          error_summary=:error,checkpoint=CAST(:checkpoint AS jsonb) WHERE run_id=:id"""), {
            "error": type(last_error).__name__ if last_error else "UnknownError", "id": run_id,
            "checkpoint": json.dumps({"phase": "failed", "window_replayed": True}),
        })
    logger.exception("Business reporting pipeline failed", exc_info=last_error)
    raise RuntimeError(
        f"Pipeline run failed: {type(last_error).__name__}") from last_error


def get_weekly_warehouse_client_performance(engine: Engine, week_start: date | None = None) -> dict[str, Any]:
    with engine.connect() as connection:
        if week_start is None:
            week_start = connection.execute(text(
                "SELECT MAX(week_start) FROM reporting.weekly_warehouse_client_performance")).scalar()
        if week_start is None:
            return {"week_start": None, "entries": []}
        rows = connection.execute(text("""SELECT warehouse,client_id,week_start,inbound_units_count,
          outbound_orders_count,stockout_events_count,discrepancy_events_count,discrepancy_rate
          FROM reporting.weekly_warehouse_client_performance WHERE week_start=:week
          ORDER BY warehouse,client_id"""), {"week": week_start}).mappings().all()
    return {"week_start": week_start, "entries": [dict(row) for row in rows]}


def get_latest_pipeline_run(engine: Engine) -> dict[str, Any] | None:
    with engine.connect() as connection:
        row = connection.execute(text("SELECT * FROM reporting.pipeline_runs WHERE pipeline_name=:name ORDER BY started_at DESC LIMIT 1"), {
                                 "name": PIPELINE_NAME}).mappings().first()
    return dict(row) if row else None


@flow(name=PIPELINE_NAME)
def weekly_warehouse_client_performance_flow(
    engine: Engine, window_start: datetime | None = None,
    window_end: datetime | None = None, *, trigger_type: str = "manual",
    request_id: str | None = None, retries: int = 3,
) -> dict[str, Any]:
    """Prefect flow entrypoint; executor owns run lifecycle and atomic load."""
    return run_weekly_pipeline(
        engine, window_start, window_end, trigger_type=trigger_type,
        request_id=request_id, retries=retries,
    )
