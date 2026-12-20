"""Unit tests for the weekly business-performance aggregation."""
from datetime import datetime, timezone
from decimal import Decimal
import sqlite3
from uuid import UUID

from fastapi.testclient import TestClient
from prefect import flow
from prefect.tasks import NO_CACHE, task_input_hash
from sqlalchemy import create_engine, event as sqlalchemy_event, text
from sqlalchemy.pool import StaticPool

from data.pipelines import pipeline
from data.pipelines.weekly_warehouse_client_performance import (
    most_recent_closed_week,
    run_weekly_pipeline,
    validate_and_transform_events,
)
from services.api.main import app


def event(event_id: str, event_type: str, tags: dict, at: datetime | None = None):
    return {"event_id": event_id, "event_type": event_type,
            "timestamp": at or datetime(2026, 7, 14, 12, tzinfo=timezone.utc), "tags": tags}


def test_aggregates_per_client_and_iso_week_and_deduplicates_ids():
    inbound = event("1", "inbound_order_created", {
                    "warehouse": "zaragoza", "client_id": "client-a", "quantity": 12})
    records = [
        inbound,
        inbound,
        event("2", "outbound_order_created", {
              "warehouse": "zaragoza", "client_id": "client-a"}),
        event("3", "inventory_discrepancy_detected", {
              "warehouse": "zaragoza", "client_id": "client-a"}),
        event("4", "stock_threshold_triggered", {
              "warehouse": "los_angeles", "client_id": "client-b"}),
    ]

    rows, rejected, duplicates = validate_and_transform_events(records)

    assert rejected == 0
    assert duplicates == 1
    assert len(rows) == 2
    first = next(row for row in rows if row["client_id"] == "client-a")
    assert first["week_start"].isoformat() == "2026-07-13"
    assert first["inbound_units_count"] == 12
    assert first["outbound_orders_count"] == 1
    assert first["discrepancy_rate"] == 1


def test_rejects_invalid_dimensions_and_quantity():
    records = [
        event("1", "inbound_order_created", {
              "warehouse": "unknown", "client_id": "client-a", "quantity": 1}),
        event("2", "inbound_order_created", {
              "warehouse": "zaragoza", "client_id": "client-a", "quantity": -1}),
    ]
    rows, rejected, duplicates = validate_and_transform_events(records)
    assert rows == []
    assert rejected == 2
    assert duplicates == 0


def test_latest_closed_week_is_utc_monday_to_monday():
    start, end = most_recent_closed_week(
        datetime(2026, 7, 20, 8, tzinfo=timezone.utc))
    assert start.isoformat() == "2026-07-13T00:00:00+00:00"
    assert end.isoformat() == "2026-07-20T00:00:00+00:00"


def business_events():
    at = datetime(2026, 7, 14, 12, tzinfo=timezone.utc)
    return [
        event("in-1", "inbound_order_created",
              {"warehouse": "zaragoza", "client_id": "client-a", "quantity": 10}, at),
        event("in-2", "inbound_order_created",
              {"warehouse": "zaragoza", "client_id": "client-a", "quantity": 7}, at),
        event("out-1", "outbound_order_created",
              {"warehouse": "zaragoza", "client_id": "client-a"}, at),
        event("out-2", "outbound_order_created",
              {"warehouse": "zaragoza", "client_id": "client-a"}, at),
        event("disc-1", "inventory_discrepancy_detected",
              {"warehouse": "zaragoza", "client_id": "client-a"}, at),
        event("stock-1", "stock_threshold_triggered",
              {"warehouse": "zaragoza", "client_id": "client-a"}, at),
        event("in-b", "inbound_order_created",
              {"warehouse": "zaragoza", "client_id": "client-b", "quantity": 4}, at),
        event("stock-b", "stock_threshold_triggered",
              {"warehouse": "zaragoza", "client_id": "client-b"}, at),
    ]


def test_business_kpis_zero_outbound_and_client_isolation():
    rows, rejected, duplicates = validate_and_transform_events(
        business_events())
    assert rejected == duplicates == 0
    assert len(rows) == 2
    client_a = next(row for row in rows if row["client_id"] == "client-a")
    client_b = next(row for row in rows if row["client_id"] == "client-b")
    assert (client_a["inbound_units_count"], client_a["outbound_orders_count"],
            client_a["stockout_events_count"], client_a["discrepancy_events_count"],
            client_a["discrepancy_rate"]) == (17, 2, 1, 1, Decimal("0.5"))
    assert (client_b["inbound_units_count"], client_b["outbound_orders_count"],
            client_b["stockout_events_count"], client_b["discrepancy_events_count"],
            client_b["discrepancy_rate"]) == (4, 0, 1, 0, Decimal(0))


def _adapt_postgres_sql(_conn, _cursor, statement, parameters, _context, _many):
    if "pg_try_advisory_lock" in statement:
        return "SELECT 1", ()
    if "pg_advisory_unlock" in statement:
        return "SELECT 1", ()
    statement = statement.replace("CAST(? AS jsonb)", "?")
    statement = statement.replace("now()", "CURRENT_TIMESTAMP")
    return statement, parameters


def reporting_engine():
    sqlite3.register_adapter(UUID, str)
    sqlite3.register_adapter(Decimal, float)
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    with engine.begin() as conn:
        conn.execute(text("ATTACH DATABASE ':memory:' AS reporting"))

    sqlalchemy_event.listen(engine, "before_cursor_execute",
                            _adapt_postgres_sql, retval=True)
    return engine


def test_upsert_idempotency_on_two_runs_and_audit_fields(monkeypatch):
    engine = reporting_engine()
    monkeypatch.setattr("data.pipelines.weekly_warehouse_client_performance._ensure_reporting_schema",
                        lambda _engine: None)
    monkeypatch.setattr("data.pipelines.weekly_warehouse_client_performance.extract_telemetry_events",
                        lambda *_args: business_events())
    # A SQLite-backed isolated fixture exercises the real load path, including
    # uniqueness and run auditing, while adapting only PostgreSQL lock/JSON syntax.
    with engine.begin() as conn:
        conn.execute(text("""CREATE TABLE reporting.weekly_warehouse_client_performance (
            id text PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))), warehouse text NOT NULL,
            client_id text NOT NULL, week_start date NOT NULL, inbound_units_count integer NOT NULL,
            outbound_orders_count integer NOT NULL, stockout_events_count integer NOT NULL,
            discrepancy_events_count integer NOT NULL, discrepancy_rate numeric NOT NULL,
            computed_at text, UNIQUE(warehouse,client_id,week_start))"""))
        conn.execute(text("""CREATE TABLE reporting.pipeline_runs (
            run_id text PRIMARY KEY, pipeline_name text, status text, trigger_type text,
            started_at text, finished_at text, window_start text, window_end text,
            source_event_count integer, output_row_count integer, checkpoint text,
            request_id text, error_summary text)"""))
    start = datetime(2026, 7, 13, tzinfo=timezone.utc)
    end = datetime(2026, 7, 20, tzinfo=timezone.utc)
    monkeypatch.setattr("data.pipelines.weekly_warehouse_client_performance.extract_telemetry_events",
                        lambda *_args: business_events())
    first = run_weekly_pipeline(engine, start, end)
    second = run_weekly_pipeline(engine, start, end)
    with engine.connect() as conn:
        output_rows = conn.execute(text(
            "SELECT count(*) FROM reporting.weekly_warehouse_client_performance")).scalar_one()
        duplicate_keys = conn.execute(text("""SELECT count(*) FROM (
            SELECT warehouse,client_id,week_start FROM reporting.weekly_warehouse_client_performance
            GROUP BY warehouse,client_id,week_start HAVING count(*) > 1)""")).scalar_one()
        audits = conn.execute(text(
            "SELECT count(*) FROM reporting.pipeline_runs WHERE status='Completed'")).scalar_one()
        audit_columns = conn.execute(
            text("PRAGMA reporting.table_info('pipeline_runs')")).all()
    assert first["output_row_count"] == second["output_row_count"] == 2
    assert output_rows == 2 and duplicate_keys == 0 and audits == 2
    assert len(audit_columns) >= 5
    engine.dispose()


def test_prefect_task_configuration_and_diagnostics_failure_is_non_blocking(monkeypatch):
    assert pipeline.transform_task.cache_key_fn is task_input_hash
    assert pipeline.transform_task.cache_expiration.total_seconds() == 3600
    assert pipeline.extract_task.retries == 2
    assert pipeline.extract_task.retry_delay_seconds == 5
    assert pipeline.extract_task.cache_policy is NO_CACHE

    class FailedState:
        def is_failed(self): return True
        def is_completed(self): return False
        def result(self): raise AssertionError(
            "Failed diagnostics result must not be read")

    monkeypatch.setattr(pipeline, "extract_task",
                        lambda *_args: business_events())
    monkeypatch.setattr(pipeline, "transform_task",
                        lambda events: validate_and_transform_events(events))
    monkeypatch.setattr(pipeline, "diagnostics_task",
                        lambda *_args, **kwargs: FailedState())
    monkeypatch.setattr(pipeline._core(), "run_weekly_pipeline",
                        lambda *_args, **_kwargs: {"status": "Completed"})
    result = pipeline.weekly_warehouse_client_performance_flow(
        object(), datetime(2026, 7, 13, tzinfo=timezone.utc),
        datetime(2026, 7, 20, tzinfo=timezone.utc))
    assert result == {"status": "Completed", "preflight": None}


def test_transform_task_reuses_cached_result_on_consecutive_calls(monkeypatch):
    calls = 0

    def transform(events):
        nonlocal calls
        calls += 1
        return validate_and_transform_events(events)

    monkeypatch.setattr(
        pipeline._core(), "validate_and_transform_events", transform)
    records = business_events()

    @flow(persist_result=True)
    def invoke_twice():
        first = pipeline.transform_task(records)
        second = pipeline.transform_task(records)
        return first, second

    first_result, second_result = invoke_twice()

    assert first_result == second_result
    assert calls == 1


def test_reporting_endpoints_use_mocks(monkeypatch):
    from services.reporting import routes
    monkeypatch.setattr(routes.database, "engine", object())
    monkeypatch.setattr(routes, "get_weekly_report",
                        lambda *_args: {"week_start": None, "entries": []})
    monkeypatch.setattr(routes, "get_latest_run",
                        lambda *_args: {"status": "Completed"})
    monkeypatch.setattr(routes, "trigger_weekly_run",
                        lambda *_args, **_kwargs: {"status": "Completed"})
    client = TestClient(app)
    assert client.get("/reporting/weekly-warehouse-client-performance").json() == {
        "week_start": None, "entries": []}
    assert client.get(
        "/reporting/pipeline-runs/latest").json() == {"status": "Completed"}
    response = client.post("/reporting/pipeline-runs",
                           headers={"Idempotency-Key": "test-run"})
    assert response.status_code == 202
    assert response.json() == {"status": "Completed",
                               "idempotency_key": "test-run"}
