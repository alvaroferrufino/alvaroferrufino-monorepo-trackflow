# Captura de telemetría: stub FastAPI, servicio frontend e instrumentación

**Rama:** `feat/telemetry-event-capture`
**Commits de implementación:** `fa3cd63` (intake API), `7fefdac` (`TelemetryService`) y `5786750` (instrumentación existente).
**Alcance:** contrato, captura y algunos emisores del backoffice; no es una plataforma de telemetría con almacenamiento o consulta analítica.

## Resultado en pocas palabras

La implementación transforma el diseño de `docs/telemetry/telemetry-plan.md` en tres capas: un endpoint FastAPI que recibe lotes y valida el envelope, el cliente `TrackFlowTelemetry` que crea eventos y los entrega en lotes, y emisores conectados a flujos concretos del backoffice. Se añadieron contratos para 23 eventos: los 21 del catálogo base y dos actividades aprobadas (`web_vital_measured`, `session_expired`). El contrato y la allowlist contemplan más eventos de los que hoy tienen productor: no se debe interpretar que los 23 se emiten.

El endpoint `POST /telemetry/events` continúa siendo un **stub**: valida y registra tipo/cantidad en logs, responde con `received`, pero no persiste ni reenvía eventos. Un `200` confirma recepción por ese endpoint, no almacenamiento duradero ni disponibilidad de dashboards.

## Conceptos desde cero

- **Stub:** implementación mínima que conserva la interfaz prevista y permite validar una llamada, pero aún no realiza todo el trabajo final (aquí no hay persistencia ni forwarding).
- **`TelemetryService`:** servicio JavaScript global `window.TrackFlowTelemetry` que centraliza la creación, filtrado, cola y transporte de eventos.
- **Lote:** varios eventos enviados en una única solicitud para reducir conexiones. El límite implementado es 20 eventos o el temporizador de 10 segundos.
- **Event Envelope:** campos comunes que envuelven `event_type` y sus `properties`, como ID, fecha y versión.
- **Allowlist:** lista explícita de propiedades aceptadas para cada evento. Se aplica en el productor frontend antes de encolar.
- **`sendBeacon`:** mecanismo del navegador diseñado para enviar datos al ocultarse/cerrarse una página sin bloquear la navegación; no permite al emisor inspeccionar una respuesta HTTP como `fetch`.
- **Web Vitals:** métricas de experiencia de carga e interacción. En esta implementación se capturan LCP, FCP, CLS, INP y TTFB cuando el navegador ofrece las entradas correspondientes.

## Arquitectura por fases: `stub -> servicio -> instrumentación`

```text
Fase 1: contrato + intake stub
[backoffice / herramienta] -- POST /telemetry/events --> [FastAPI valida y registra tipos]
                                                           └─ sin persistencia ni forwarding

Fase 2: servicio de captura frontend
[track(event_type, properties)] -> allowlist -> envelope -> cola -> lote/reintento/beacon

Fase 3: emisores conectados a UI real
[login / guard / lista / errores / navegación / PerformanceObserver]
                                 -> TrackFlowTelemetry.track(...)
                                 -> POST /telemetry/events
```

1. **Stub (`fa3cd63`):** `services/api/routes/telemetry.py` declara `POST /telemetry/events`, recibe `TelemetryEventBatch`, valida los modelos y responde cuántos eventos recibió. Es una puerta de entrada de prueba, no un colector productivo.
2. **Servicio (`7fefdac`):** `uis/backoffice/lib/telemetry.js` publica `window.TrackFlowTelemetry.track(eventType, properties)`. Centraliza envelope, filtros, cola, batching, reintentos y envío al endpoint configurado.
3. **Instrumentación (`5786750`):** se cargan `telemetry-config.js` y `telemetry.js` en páginas existentes del backoffice e inventario (incluido login) y se conectan emisores a autenticación, vista de productos, apertura de módulo, errores y Performance APIs del navegador.

El flujo real usa `NEXT_PUBLIC_TELEMETRY_ENDPOINT`, cuyo valor por defecto en `uis/backoffice/lib/telemetry-config.js` es `http://localhost:8000/telemetry/events`. El servicio no es un SDK universal y no representa productores backend para cada evento de negocio.

## Dentro de `TelemetryService`

### Captura y Event Envelope

La API pública es `track(eventType, properties)`. Al aceptar un evento, el servicio genera automáticamente:

- `eventId`: UUID.
- `timestamp`: fecha/hora ISO del cliente.
- `sessionId`: ID pseudónimo generado para la sesión autenticada; `null` si no hay usuario autenticado. Cambia cuando cambia el `sub` leído del token.
- `userId`: `sub` opaco del token, o `null`.
- `event_type`, `schemaVersion: "1.0"` y `requestId` UUID.
- `properties`: proyección de las claves recibidas a la allowlist del tipo de evento.

`requestId` aquí se genera en el navegador; no se garantiza que correlacione con un ID de solicitud del backend. El cliente decodifica el `sub` del token para este envelope, pero no incluye el token.

### Cola, lotes y periodicidad

- `BATCH_SIZE = 20`: al alcanzar 20 eventos, intenta enviar un `POST` con `{ "events": [...] }`.
- `FLUSH_INTERVAL_MS = 10_000`: si no se llena el lote, programa la descarga después de 10 segundos.
- Si la página pasa a `visibilityState === "hidden"`, o dispara `pagehide`, intenta un flush mediante `navigator.sendBeacon`.
- Un fallo de `sendBeacon` vuelve a colocar los eventos al inicio de la cola. El resultado HTTP de ese envío no es observable desde Beacon.

### Reintentos y descarte

Para un flush con `fetch`, se permiten **3 reintentos después del intento inicial**. Los retardos exponenciales se calculan como `250 ms`, `500 ms` y `1000 ms`. Tras el cuarto intento fallido, el lote se descarta; no existe almacenamiento durable local. Eventos nuevos pueden volver a programar una descarga por separado.

### Filtrado por allowlist

El servicio rechaza tipos de evento desconocidos y elimina claves que no pertenezcan a `PROPERTY_ALLOWLISTS[eventType]` antes de `queue.push(...)`. Añade comprobaciones puntuales para `session_expired.reason`, `web_vital_measured.metric/value` y `login_failed.reason_code`; para `inventory_list_viewed` completa dimensiones ausentes con `null`.

Esto es filtrado de claves, no validación completa del JSON Schema para todos los tipos. No se debe enviar PII, carrier, recipient, tracking, valores de formularios, query strings ni errores en texto. La API valida el envelope/modelos, pero la política de privacy también requiere que el productor no capture datos indebidos.

## Qué se instrumentó realmente

### Eventos conectados a flujos existentes

| Evento                     | Clasificación en catálogo                     | Productor comprobable                                                                                                                                                         |
| -------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `backoffice_module_opened` | `identified_opportunity`                      | Al cargar el cliente de telemetría en las páginas configuradas; módulo y `entry_point` son enums estáticos.                                                                   |
| `inventory_list_viewed`    | `identified_opportunity`                      | `uis/backoffice/inventory/products/products.js`, al renderizar productos; se envía bucket de resultados y dimensiones no resueltas como `null`, sin SKU, búsqueda ni nombres. |
| `login_succeeded`          | `identified_opportunity`                      | `uis/backoffice/login.js`, después de una respuesta válida de login; solo `auth_method` y `outcome`.                                                                          |
| `login_failed`             | `identified_opportunity`                      | `uis/backoffice/login.js`, para rechazo HTTP o error de red; `reason_code` es controlado, sin correo ni password.                                                             |
| `session_expired`          | Actividad adicional, `identified_opportunity` | `uis/backoffice/lib/auth.js`, cuando `guard()` encuentra un token presente pero expirado/inválido; reason `token_expired`.                                                    |
| `backoffice_action_failed` | `identified_opportunity`                      | Listeners globales `error` y `unhandledrejection` del cliente; solo módulo/acción/clase fija, sin texto de excepción ni stack.                                                |

### Métricas instrumentadas: actividad adicional

`PerformanceObserver` emite `web_vital_measured` para:

- `LCP` (`largest-contentful-paint`, `startTime`).
- `FCP` (entrada `paint`, `startTime`).
- `CLS` (suma/valor por entrada `layout-shift` sin input reciente).
- `INP` (duración de entradas `event` disponibles).
- `TTFB` (`responseStart` de la entrada `navigation`).

Las propiedades `page` y `route_family` salen de una tabla de rutas estáticas; no se envía la URL, query ni referrer. La disponibilidad depende del navegador y de las entradas Performance API soportadas; no todas las métricas se garantizan en todos los clientes.

### Eventos del catálogo sin productor implementado

Los **5 `mandatory`** del catálogo son `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, `direct_stock_edit_rejected` e `inventory_discrepancy_detected`. **Ninguno se emite actualmente.** Los eventos inbound/outbound requieren completar la dimensión estable `client_id` y configurar un publisher backend real; los otros tres requieren operaciones de umbral, rechazo de edición directa o auditoría física que hoy no están presentes. El plan los deja explícitamente pendientes, sin cliente falso ni hooks no-op.

Tampoco tienen productor real los demás identificados del catálogo: `product_sku_lookup_performed`, `inbound_order_validation_failed`, `outbound_order_validation_failed`, `access_denied`, `api_request_slow`, `api_request_failed`, `api_validation_rejected`, `inventory_order_form_abandoned`, `supplier_record_created`, `incident_analysis_completed` y `user_profile_updated`. Que la allowlist exista no significa que el evento sea generado.

## Privacidad, límites y decisiones

- Nunca incluir PII ni secretos: email, password, token, nombre/contacto, texto libre, cuerpo de request o formulario, stack o mensaje de error.
- No incluir **carrier**, **recipient**, dirección, delivery instructions ni tracking number en eventos de inventario ni contexto copiado a logs.
- No transmitir pathname/query/referrer completos; `page` y `route_family` son valores estáticos.
- `inventory_list_viewed` no incluye nombre, SKU ni search term; el volumen se expresa como bucket.
- La cola es en memoria y descarta el batch tras reintentos fallidos. `sendBeacon` solo reporta si pudo encolar en el navegador, no un HTTP 200 confirmado.
- El endpoint actual registra cantidad y `event_type`, pero no tiene almacenamiento, forwarding, autenticación específica, retención, consulta o dashboard implementados en esta fase.
- El esquema tiene 23 eventos, pero el plan especifica **21 base: 5 `mandatory` y 16 `identified_opportunity`**, más `web_vital_measured` y `session_expired`. La tabla de totales del plan sigue describiendo el catálogo base de 21.

## Verificación y prueba manual en DevTools

La suite frontend asociada a la entrega contiene pruebas de envelope, batch de 20, reintentos, descarte, allowlist y actividad adicional; la suite backend valida el intake/modelos. Para comprobar manualmente el transporte:

1. Iniciar la API y el backoffice en el entorno local configurado; no dejar esos procesos en segundo plano tras la revisión.
2. Abrir DevTools → **Network**, activar **Preserve log** y filtrar por `telemetry/events`.
3. Confirmar que `NEXT_PUBLIC_TELEMETRY_ENDPOINT` apunta al intake de esa API.
4. Producir eventos navegando por una página instrumentada, haciendo login (con éxito o fallo controlado) o cargando la lista; se puede esperar el intervalo de 10 s o juntar 20 eventos para `fetch`.
5. Confirmar solicitud `POST /telemetry/events`, payload `{events: [...]}` sin PII ni campos fuera de allowlist, y respuesta **HTTP 200** con `received`.
6. Para el camino `sendBeacon`, cambiar de pestaña o navegar mientras quedan eventos pendientes. DevTools puede mostrar el request Beacon, pero ese transporte no ofrece al código una respuesta legible; verificar el resultado HTTP en Network/API. Capturar una evidencia de la solicitud y respuesta `200` con datos sensibles ocultos y adjuntarla al PR.

No se afirma aquí que esa prueba manual se haya ejecutado ni que exista una captura adjunta.

## Aprendizajes concretos

- Una arquitectura en fases permite probar primero el contrato, luego el transporte y finalmente conectar emisores sin fingir que el stub ya es una plataforma.
- Centralizar envelope, allowlist y entrega reduce la posibilidad de que cada pantalla invente su propio formato.
- Una allowlist de claves es una frontera útil, pero no sustituye validar enums/rangos/requeridos ni revisar los valores que se le entregan.
- El cliente puede mejorar la experiencia de transporte; no puede convertir un `sendBeacon` en garantía de entrega durable.
- La lista de eventos planeados y la lista de productores implementados deben comunicarse por separado.
- Un evento obligatorio sin operación real, dimensión estable o publisher no debe simularse con datos placeholder: se documenta como pendiente.
