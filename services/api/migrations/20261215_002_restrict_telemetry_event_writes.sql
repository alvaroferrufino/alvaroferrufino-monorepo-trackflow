-- Route telemetry writes through the API's per-event schema validation.
REVOKE ALL ON TABLE public.telemetry_events
    FROM service_role;

DROP POLICY IF EXISTS telemetry_events_insert_only
    ON public.telemetry_events;

ALTER TABLE public.telemetry_events
    DROP CONSTRAINT IF EXISTS telemetry_events_service_check;
ALTER TABLE public.telemetry_events
    ADD CONSTRAINT telemetry_events_service_check
    CHECK (service = 'trackflow-api');
