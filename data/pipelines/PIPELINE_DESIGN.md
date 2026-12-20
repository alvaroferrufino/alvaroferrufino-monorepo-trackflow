# Weekly Warehouse & Client Performance Pipeline Design

## Current state and business gap

The existing `GET /telemetry/report` in `services/api/routes/telemetry.py` and `services/telemetry/analysis.py` produce technical telemetry aggregates for explicitly bounded time intervals; they do not produce the warehouse/client operational rollup Thomas needs. The missing business deliverable is a weekly report for Thomas (CEO) and Ana (Head of Warehouse Operations), ready Monday morning in UTC. Its stockout frequency is also an early warning signal relevant to Miguel's client-expectation work.

## Purpose

The pipeline produces the **Weekly Warehouse & Client Performance Report** with the four KPIs **Inbound Volume**, **Outbound Throughput**, **Stockout Frequency**, and **Discrepancy Rate**, using only `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, and `inventory_discrepancy_detected`.

## Source facts and boundaries

The source is `public.telemetry_events`, created by `services/api/migrations/20261215_001_create_telemetry_events.sql`, and is strictly read-only to this pipeline. Its eight columns are `event_id`, `event_type`, `timestamp`, `service`, `schema_version`, `session_id`, `user_id`, and `tags`. Ingestion maps validated event `properties` into `tags`; inventory payloads include `quantity`, `quantity_delta`, `system_quantity`, `client_id`, and `warehouse` as applicable. The database's per-event allowlists constrain valid tag keys. The envelope's optional `requestId` arrives at intake but is intentionally not persisted in this table. For traceability, each pipeline attempt receives a `run_id`; logs from ingestion should retain/correlate the opaque request ID with the accepted event IDs where available, while pipeline audit records and structured logs carry `run_id` and source event/window context. Never claim `requestId` can be recovered by querying `public.telemetry_events`.

Only the four event types named above feed v1. Do not widen the source scope. Each output row is isolated to one `client_id`; no row combines clients. The report has no currency dimension.

## Extraction, incremental updates, and transformation

Extract only the four source event types and only the required fields (`event_id`, `event_type`, `timestamp`, `tags`), selecting a half-open UTC interval `[start, end)`; never issue writes against the source. Partition timestamps into ISO weeks in UTC, with `week_start` equal to that week's Monday. Dimensions are the exact warehouse values `los_angeles` and `zaragoza`, `client_id`, and `week_start`.

The scheduled run processes the newly closed ISO week each Monday UTC. Run the Prefect entrypoint with `python data/pipelines/pipeline.py` (or `uv run python data/pipelines/pipeline.py` in the managed environment); optional UTC start and exclusive end arguments request an explicit full ISO week. Keep a durable extraction checkpoint/window in run metadata; a retry or requested backfill re-reads the complete affected week(s), rather than relying on a fragile timestamp-only cursor. Late-arriving events are included by reprocessing their event-time week and upserting the recomputed complete aggregate. The incoming envelope names the identifier `eventId`; ingestion persists it as `event_id`, the source primary key. Duplicate persisted `event_id` rows therefore cannot exist; duplicate intake retries carrying the same `eventId` are deduplicated before storage. If duplicate IDs are nevertheless observed in an extracted buffer or replay, count an ID once and record the anomaly; do not silently double-count. Aggregate inbound `quantity` as units, count outbound events as orders, count threshold events, count discrepancy events, and compute discrepancy rate as discrepancy count divided by outbound count (zero when the denominator is zero). Validate required dimensions, known warehouse values, numeric quantities, and nonnegative counts; quarantine/report invalid rows in run metadata without changing the source.

## Data flow

```mermaid
flowchart LR
    subgraph Extract
        S[(public.telemetry_events)] --> E[Read-only bounded extraction]
    end
    subgraph Transform
        E --> T[Validate, deduplicate by event_id, assign ISO week UTC]
        T --> A[Aggregate per warehouse, client_id, week_start]
    end
    subgraph Load
        A --> U[Upsert weekly aggregates]
        U --> D[(reporting.weekly_warehouse_client_performance)]
        U --> R[(reporting.pipeline_runs)]
    end
```

## Destination and separation

Create a dedicated `reporting` schema; never write reports or run state into `public.telemetry_events`. The output table is `reporting.weekly_warehouse_client_performance`:

| Column                     | Type                                            | Meaning                                      |
| -------------------------- | ----------------------------------------------- | -------------------------------------------- |
| `id`                       | `uuid` primary key, default `gen_random_uuid()` | Stable row identity.                         |
| `warehouse`                | `text not null`                                 | `los_angeles` or `zaragoza`.                 |
| `client_id`                | `text not null`                                 | Single client owning this row.               |
| `week_start`               | `date not null`                                 | Monday of the ISO week in UTC.               |
| `inbound_units_count`      | `integer not null default 0`                    | Sum of inbound `quantity`.                   |
| `outbound_orders_count`    | `integer not null default 0`                    | Count of outbound orders.                    |
| `stockout_events_count`    | `integer not null default 0`                    | Count of threshold events.                   |
| `discrepancy_events_count` | `integer not null default 0`                    | Count of discrepancy events.                 |
| `discrepancy_rate`         | `numeric not null default 0`                    | Discrepancy count / outbound count, or zero. |
| `computed_at`              | `timestamptz not null default now()`            | Time the aggregate was last computed.        |

Enforce `unique (warehouse, client_id, week_start)`. This is the idempotency key for report rows and supports atomic upsert of a full recomputation.

## Resilience, idempotency, and audit log

Each attempt gets a unique `run_id` and an audit row in `reporting.pipeline_runs`. Suggested minimum auditable fields:

| Field                | Type                        | Audit purpose                                                                                                          |
| -------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `run_id`             | `uuid` primary key          | Correlates the attempt, structured logs, checkpoints, and failures.                                                    |
| `pipeline_name`      | `text not null`             | Identifies the pipeline independently of future jobs.                                                                  |
| `status`             | `text not null`             | Records `Running`, `Completed`, or `Failed`.                                                                           |
| `trigger_type`       | `text not null`             | Distinguishes scheduled cron from manual/API execution.                                                                |
| `started_at`         | `timestamptz not null`      | Establishes the attempt start and duration baseline.                                                                   |
| `finished_at`        | `timestamptz null`          | Records completion/failure time.                                                                                       |
| `window_start`       | `timestamptz not null`      | Beginning of the extracted half-open window.                                                                           |
| `window_end`         | `timestamptz not null`      | End of the extracted half-open window.                                                                                 |
| `source_event_count` | `bigint not null default 0` | Makes input volume auditable.                                                                                          |
| `output_row_count`   | `bigint not null default 0` | Makes output volume auditable.                                                                                         |
| `checkpoint`         | `jsonb null`                | Stores completed extraction/transform progress for recovery.                                                           |
| `request_id`         | `text null`                 | Optional opaque correlation value captured from the triggering request/log; it is not sourced from `telemetry_events`. |
| `error_summary`      | `text null`                 | Human-readable failure cause without secrets or payload PII.                                                           |

The briefing's report idempotency strategy is upsert on `(warehouse, client_id, week_start)`; an HTTP `Idempotency-Key` is only an additional defense for retrying manual run requests, not a replacement for that uniqueness constraint. If a run fails during Load after some aggregate rows have committed, its status becomes `Failed` and checkpoint/logs record the completed window/phase. The second run re-extracts and recomputes the affected complete week, then upserts the same keys: already committed rows are replaced with the same deterministic values, remaining rows are inserted, and no duplicate report rows result. Mark `Completed` only after the entire output set is committed and verified. Where possible, load a complete week in one transaction; never mark a partial load successful.

If the database is unavailable, fail visibly, retain the last durable checkpoint and run metadata when possible, and retry with bounded exponential backoff. A checkpoint is advisory progress, not proof that report rows committed; recovery reconciles by rerunning the complete affected week. Events buffered offline by ingestion may arrive after the first weekly run; event-time week assignment plus late-arrival reprocessing/backfill repairs the affected week. Buffer loss, prolonged disconnection, or missing ingestion logs can still create a gap and must be surfaced as an alert, not mistaken for zero activity.

## Observability, recovery, and concurrency

Distinguish **silence** (no qualifying source events or no new arrivals) from **true absence** (a completed, healthy extraction found zero qualifying events). Publish run status, duration, source/output counts, rejected-row counts, window, retry count, and last successful completion. Alert on failures, stale Monday reports, unexpected volume changes, and mismatches between ingestion evidence and extracted rows. Correlate request logs using opaque `requestId` when supplied, and always use `run_id` across pipeline logs and audit state; the source table cannot provide request-level correlation.

Persist checkpoints at safe stage/window boundaries, but recover from database outages by replaying the full affected week and reconciling with destination unique keys. Offline ingestion buffers can delay or lose visibility of events, so monitor buffer age/backlog and late-event corrections. Use `Idempotency-Key` for repeated manual trigger requests as a design reinforcement. Prevent concurrent execution for the same pipeline/window using a database advisory lock or equivalent lease with expiry and owner `run_id`; both cron and manual triggers must acquire it. A competing run should return/report an already-running conflict or join the existing run, never write concurrently without coordination.

## Prefect mapping (implementation phase)

The implementation maps the design to a Prefect flow, without placing orchestration code in this design document:

- Main flow: `weekly_warehouse_client_performance_flow`, accepts an explicit UTC window or resolves the most recently closed ISO week.
- Task `extract_telemetry_events`: bounded read-only extraction from `public.telemetry_events`.
- Task `validate_and_transform_events`: validation, event-ID deduplication, ISO-week assignment, and per-client aggregation.
- Task `upsert_weekly_performance`: atomic/idempotent load to `reporting.weekly_warehouse_client_performance`.
- Task `record_pipeline_run`: create/update `reporting.pipeline_runs`, counts, checkpoint, and terminal status (or implement the state transitions around the flow lifecycle).

The run lifecycle is `Running` → `Completed` only after verified load; any unrecovered error ends as `Failed`. Prefect subflows belong to Part 3 and are deliberately not specified as implemented here. Use Prefect blocks for database credentials and environment-specific configuration; keep secrets out of source, logs, and run parameters.

## Planned `services/reporting/` endpoints

These are new reporting routes, separate from telemetry routes; they do not modify `GET /telemetry/report`:

| Endpoint                                             | Responsibility and pipeline invocation                                                                                                                                                                                    |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /reporting/weekly-warehouse-client-performance` | Calls planned `get_weekly_warehouse_client_performance(week_start)` in `data/pipelines/`; performs a read-only destination query for optional `week_start` (default: most recent computed week), with no flow invocation. |
| `GET /reporting/pipeline-runs/latest`                | Calls planned `get_latest_pipeline_run()` in `data/pipelines/`; performs a read-only query of `reporting.pipeline_runs`, with no flow invocation.                                                                         |
| `POST /reporting/pipeline-runs`                      | Calls planned `trigger_weekly_warehouse_client_performance_run(window, idempotency_key)` in `data/pipelines/`; this starts or deduplicates `weekly_warehouse_client_performance_flow` and returns run metadata.           |

The scheduled Monday UTC trigger invokes the same main flow. The reporting service owns API contracts and reads/writes to reporting state as authorized; the pipeline owns source extraction and aggregation. `services/telemetry/analysis.py`, telemetry route implementation, and `GET /telemetry/report` remain out of scope and unchanged.
