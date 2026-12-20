CREATE SCHEMA IF NOT EXISTS reporting;

CREATE TABLE IF NOT EXISTS reporting.weekly_warehouse_client_performance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    warehouse TEXT NOT NULL CHECK (warehouse IN ('los_angeles', 'zaragoza')),
    client_id TEXT NOT NULL,
    week_start DATE NOT NULL,
    inbound_units_count INTEGER NOT NULL DEFAULT 0 CHECK (inbound_units_count >= 0),
    outbound_orders_count INTEGER NOT NULL DEFAULT 0 CHECK (outbound_orders_count >= 0),
    stockout_events_count INTEGER NOT NULL DEFAULT 0 CHECK (stockout_events_count >= 0),
    discrepancy_events_count INTEGER NOT NULL DEFAULT 0 CHECK (discrepancy_events_count >= 0),
    discrepancy_rate NUMERIC NOT NULL DEFAULT 0 CHECK (discrepancy_rate >= 0),
    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_weekly_warehouse_client UNIQUE (warehouse, client_id, week_start)
);

CREATE TABLE IF NOT EXISTS reporting.pipeline_runs (
    run_id UUID PRIMARY KEY,
    pipeline_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Running', 'Completed', 'Failed')),
    trigger_type TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    source_event_count BIGINT NOT NULL DEFAULT 0,
    output_row_count BIGINT NOT NULL DEFAULT 0,
    checkpoint JSONB,
    request_id TEXT,
    error_summary TEXT
);

CREATE INDEX IF NOT EXISTS ix_pipeline_runs_latest
    ON reporting.pipeline_runs (pipeline_name, started_at DESC);
