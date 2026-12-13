# Aprendizaje: reintentos del outbox de telemetría

El forwarding del outbox debe tratarse como una entrega eventual y best-effort, no como parte del éxito de persistir una telemetría. TrackFlow conserva el evento validado y deduplicado; cuando falla el destino, guarda el siguiente intento con backoff exponencial y evita retries antes de tiempo.

En la implementación actual, el máximo es de 8 intentos, el primer retraso es 1 segundo y el tope es 1 hora. Al agotar intentos, el registro pasa a `dead_letter`. `telemetry-outbox-worker` ofrece un proceso periódico independiente (`--interval`, o `--once` para una pasada); debe desplegarse/gestionarse como proceso separado, no se inicia dentro de FastAPI. Un `Lock` local evita despacho concurrente duplicado dentro del mismo proceso, pero no sustituye coordinación distribuida si se ejecutan varias réplicas del worker.

Un administrador puede consultar `GET /admin/telemetry/dead-letters` (metadatos sin payload, hasta 500 registros) y reencolar hasta 100 IDs con `POST /admin/telemetry/dead-letters/retry`. El endpoint reinicia intentos/estado y dispara un dispatch inmediato si existe `TRACKFLOW_TELEMETRY_FORWARD_URL`.

La consulta del lote usa `sqlmodel.select()` con `Session.exec()`; preferir estas APIs a `session.query()` evita la deprecación de SQLModel y mantiene tipado idiomático. El retraso se calcula con `datetime.timedelta` importado explícitamente. Las pruebas deben verificar intentos, disponibilidad temporal, transición terminal y persistencia; la documentación no debe prometer entrega garantizada.
