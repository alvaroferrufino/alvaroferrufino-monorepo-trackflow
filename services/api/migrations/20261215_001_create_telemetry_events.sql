-- Store one allowlisted telemetry event per row.
-- requestId is intentionally omitted to keep the table at eight columns.
CREATE TABLE IF NOT EXISTS public.telemetry_events (
    event_id UUID PRIMARY KEY,
    event_type TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    service TEXT NOT NULL DEFAULT 'trackflow-api',
    schema_version TEXT NOT NULL,
    session_id TEXT,
    user_id TEXT,
    tags JSONB NOT NULL,
    CONSTRAINT telemetry_events_schema_version_check
        CHECK (schema_version ~ '^[0-9]+[.][0-9]+$'),
    CONSTRAINT telemetry_events_tags_object_check
        CHECK (jsonb_typeof(tags) = 'object'),
    CONSTRAINT telemetry_events_tags_allowlist_check CHECK (
        CASE event_type
            WHEN 'inbound_order_created' THEN
                (tags - ARRAY['actor_role', 'client_id', 'order_id', 'product_category', 'product_id', 'quantity', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'order_id']::TEXT[])
            WHEN 'outbound_order_created' THEN
                (tags - ARRAY['actor_role', 'client_id', 'order_id', 'product_category', 'product_id', 'quantity', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'order_id']::TEXT[])
            WHEN 'stock_threshold_triggered' THEN
                (tags - ARRAY['client_id', 'product_category', 'product_id', 'quantity', 'threshold', 'threshold_rule_id', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'threshold']::TEXT[])
            WHEN 'direct_stock_edit_rejected' THEN
                (tags - ARRAY['actor_role', 'client_id', 'product_category', 'product_id', 'quantity', 'reason_code', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'actor_role', 'reason_code']::TEXT[])
            WHEN 'inventory_discrepancy_detected' THEN
                (tags - ARRAY['audit_id', 'client_id', 'product_category', 'product_id', 'quantity', 'quantity_delta', 'system_quantity', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'system_quantity', 'quantity_delta', 'audit_id']::TEXT[])
            WHEN 'inventory_list_viewed' THEN
                (tags - ARRAY['client_id', 'filter_count', 'product_category', 'product_id', 'quantity', 'result_count_bucket', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity']::TEXT[])
            WHEN 'product_sku_lookup_performed' THEN
                (tags - ARRAY['client_id', 'duration_ms', 'outcome', 'product_category', 'product_id', 'quantity', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'outcome', 'duration_ms']::TEXT[])
            WHEN 'inbound_order_validation_failed' THEN
                (tags - ARRAY['client_id', 'field_group', 'product_category', 'product_id', 'quantity', 'reason_code', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'reason_code']::TEXT[])
            WHEN 'outbound_order_validation_failed' THEN
                (tags - ARRAY['client_id', 'field_group', 'product_category', 'product_id', 'quantity', 'reason_code', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['warehouse', 'client_id', 'product_id', 'product_category', 'quantity', 'reason_code']::TEXT[])
            WHEN 'login_succeeded' THEN
                (tags - ARRAY['actor_role', 'auth_method', 'outcome']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['auth_method', 'outcome']::TEXT[])
            WHEN 'login_failed' THEN
                (tags - ARRAY['auth_method', 'outcome', 'reason_code']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['auth_method', 'reason_code', 'outcome']::TEXT[])
            WHEN 'access_denied' THEN
                (tags - ARRAY['reason_code', 'role', 'route_family']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['route_family', 'reason_code']::TEXT[])
            WHEN 'api_request_slow' THEN
                (tags - ARRAY['duration_ms', 'method', 'route_family', 'status_code', 'threshold_ms']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['route_family', 'method', 'status_code', 'duration_ms', 'threshold_ms']::TEXT[])
            WHEN 'api_request_failed' THEN
                (tags - ARRAY['failure_class', 'method', 'route_family', 'status_code']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['route_family', 'method', 'status_code', 'failure_class']::TEXT[])
            WHEN 'api_validation_rejected' THEN
                (tags - ARRAY['field_group', 'method', 'reason_code', 'route_family']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['route_family', 'method', 'reason_code']::TEXT[])
            WHEN 'backoffice_action_failed' THEN
                (tags - ARRAY['action', 'failure_class', 'module', 'request_id']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['module', 'action', 'failure_class']::TEXT[])
            WHEN 'backoffice_module_opened' THEN
                (tags - ARRAY['entry_point', 'module']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['module']::TEXT[])
            WHEN 'inventory_order_form_abandoned' THEN
                (tags - ARRAY['elapsed_seconds_bucket', 'order_type', 'step', 'warehouse']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['order_type', 'step']::TEXT[])
            WHEN 'supplier_record_created' THEN
                (tags - ARRAY['category', 'country', 'status', 'supplier_id']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['supplier_id', 'country', 'category', 'status']::TEXT[])
            WHEN 'incident_analysis_completed' THEN
                (tags - ARRAY['analysis_id_hash', 'duration_ms', 'invalid_count', 'total_count', 'valid_count']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['analysis_id_hash', 'total_count', 'valid_count', 'invalid_count', 'duration_ms']::TEXT[])
            WHEN 'user_profile_updated' THEN
                (tags - ARRAY['actor_role', 'field_groups', 'user_id_hash']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['user_id_hash', 'field_groups']::TEXT[])
            WHEN 'web_vital_measured' THEN
                (tags - ARRAY['metric', 'page', 'route_family', 'value']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['metric', 'value', 'route_family', 'page']::TEXT[])
            WHEN 'session_expired' THEN
                (tags - ARRAY['reason']::TEXT[] = '{}'::JSONB)
                AND (tags ?& ARRAY['reason']::TEXT[])
            ELSE FALSE
        END
    )
);

COMMENT ON TABLE public.telemetry_events IS
    'Append-only telemetry event storage. requestId is intentionally not persisted.';
COMMENT ON COLUMN public.telemetry_events.service IS
    'Stable service identifier; defaults to trackflow-api.';
COMMENT ON COLUMN public.telemetry_events.tags IS
    'Event-specific properties only; keys are constrained by the telemetry JSON Schema allowlists.';

CREATE INDEX IF NOT EXISTS idx_telemetry_events_timestamp
    ON public.telemetry_events (timestamp);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_event_type
    ON public.telemetry_events (event_type);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_tags_gin
    ON public.telemetry_events USING GIN (tags);

ALTER TABLE public.telemetry_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.telemetry_events FORCE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.telemetry_events
    FROM PUBLIC, anon, authenticated, service_role, postgres;
GRANT INSERT ON TABLE public.telemetry_events TO service_role, postgres;

DROP POLICY IF EXISTS telemetry_events_insert_only ON public.telemetry_events;
CREATE POLICY telemetry_events_insert_only
    ON public.telemetry_events
    FOR INSERT
    TO service_role
    WITH CHECK (TRUE);
