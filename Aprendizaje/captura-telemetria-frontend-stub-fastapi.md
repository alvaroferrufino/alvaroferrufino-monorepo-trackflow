# Captura de telemetría: intake FastAPI, servicio frontend e instrumentación

**Rama:** `feat/telemetry-event-capture`
**Commits de implementación:** `fa3cd63` (intake API), `7fefdac` (`TelemetryService`) y `5786750` (instrumentación existente).
**Alcance:** contrato, captura frontend, flujos obligatorios de inventario y outbox SQL con forwarding opcional; no es una plataforma de consulta analítica.

## Resultado en pocas palabras

La implementación transforma el diseño de `docs/telemetry/telemetry-plan.md` en tres capas: intake FastAPI validado contra el catálogo, outbox persistente con deduplicación por `eventId` y forwarding opcional, y cliente `TrackFlowTelemetry`. Hay contratos para 23 eventos. Los cinco obligatorios de inventario cuentan con flujos backend; varios eventos de oportunidad siguen sin productor, por lo que no se afirma cobertura de emisión del 100%.

`POST /telemetry/events` persiste eventos validados en `TelemetryOutbox`, deduplica por `eventId` y responde el número de eventos nuevos guardados. Si se configura `TRACKFLOW_TELEMETRY_FORWARD_URL`, intenta forwarding HTTP inline. El outbox persiste `next_attempt_at`, aplica backoff exponencial (1 s inicial, máximo 1 h) y pasa a `dead_letter` tras 8 intentos. Para reintento periódico se puede ejecutar el proceso independiente `telemetry-outbox-worker` (configurable con `--interval`, o `--once` para una ejecución); sin ese proceso, los intentos sólo se disparan cuando otro flujo llama al dispatcher. Las rutas `GET /admin/telemetry/dead-letters` y `POST /admin/telemetry/dead-letters/retry` requieren rol admin; la primera expone metadatos, no el payload, y la segunda reencola hasta 100 IDs por solicitud. Un `200` de intake confirma persistencia, no entrega al destino ni dashboards.

## Conceptos desde cero

- **Outbox:** cola SQL persistente de eventos validados, con estado de entrega, intentos y deduplicación por `eventId`.
- **`TelemetryService`:** servicio JavaScript global `window.TrackFlowTelemetry` que centraliza la creación, filtrado, cola y transporte de eventos.
- **Lote:** varios eventos enviados en una única solicitud para reducir conexiones. El límite implementado es 20 eventos o el temporizador de 10 segundos.
- **Event Envelope:** campos comunes que envuelven `event_type` y sus `properties`, como ID, fecha y versión.
- **Allowlist:** lista explícita de propiedades aceptadas para cada evento. Se aplica en el productor frontend antes de encolar.
- **`sendBeacon`:** mecanismo del navegador diseñado para enviar datos al ocultarse/cerrarse una página sin bloquear la navegación; no permite al emisor inspeccionar una respuesta HTTP como `fetch`.
- **Web Vitals:** métricas de experiencia de carga e interacción. En esta implementación se capturan LCP, FCP, CLS, INP y TTFB cuando el navegador ofrece las entradas correspondientes.

## Arquitectura: contrato -> intake -> instrumentación

```text
Fase 1: contrato + intake
[backoffice / herramienta] -- POST /telemetry/events --> [FastAPI valida y persiste outbox]
                                                           └─ forwarding inline opcional

Fase 2: servicio de captura frontend
[track(event_type, properties)] -> allowlist -> envelope -> cola -> lote/reintento/beacon

Fase 3: emisores conectados a UI real
[login / guard / lista / errores / navegación / PerformanceObserver]
                                 -> TrackFlowTelemetry.track(...)
                                 -> POST /telemetry/events
```

1. **Intake/outbox:** `services/api/routes/telemetry.py` valida contra `docs/telemetry/event-schemas.json`, persiste el envelope en SQL y ofrece forwarding inline mediante `TRACKFLOW_TELEMETRY_FORWARD_URL`.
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

Para un flush con `fetch`, se permiten **3 reintentos después del intento inicial**. Los retardos exponenciales se calculan como `250 ms`, `500 ms` y `1000 ms`. Si todos fallan, el batch se guarda temporalmente en `sessionStorage` (máximo 100 eventos, TTL 24 h) y se restaura para reintento durante la misma sesión de pestaña. El contenido persistido es el envelope ya filtrado por allowlist; no se guarda token ni texto de formulario. `sessionStorage` puede estar deshabilitado/limpio por el navegador y no es almacenamiento durable. Al ocultar la página se intenta `sendBeacon`; el batch permanece persistido porque Beacon no permite confirmar entrega. El intake deduplica por `eventId` para mitigar reenvíos.

### Filtrado por allowlist

El servicio rechaza tipos de evento desconocidos y elimina claves que no pertenezcan a `PROPERTY_ALLOWLISTS[eventType]` antes de `queue.push(...)`. Añade comprobaciones puntuales para `session_expired.reason`, `web_vital_measured.metric/value` y `login_failed.reason_code`; para `inventory_list_viewed` completa dimensiones ausentes con `null`.

Esto es filtrado de claves. El backend valida cada evento con `jsonschema` Draft-07 y `FormatChecker`, además mantiene controles extra para la allowlist y las dimensiones obligatorias de inventario. No se debe enviar PII, carrier, recipient, tracking, valores de formularios, query strings ni errores en texto.

## Qué se instrumentó realmente

### Eventos conectados a flujos existentes

| Evento                                                                 | Clasificación en catálogo                     | Productor comprobable                                                                                                                                                         |
| ---------------------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `backoffice_module_opened`                                             | `identified_opportunity`                      | Al cargar el cliente de telemetría en las páginas configuradas; módulo y `entry_point` son enums estáticos.                                                                   |
| `inventory_list_viewed`                                                | `identified_opportunity`                      | `uis/backoffice/inventory/products/products.js`, al renderizar productos; se envía bucket de resultados y dimensiones no resueltas como `null`, sin SKU, búsqueda ni nombres. |
| `login_succeeded`                                                      | `identified_opportunity`                      | `uis/backoffice/login.js`, después de una respuesta válida de login; solo `auth_method` y `outcome`.                                                                          |
| `login_failed`                                                         | `identified_opportunity`                      | `uis/backoffice/login.js`, para rechazo HTTP o error de red; `reason_code` es controlado, sin correo ni password.                                                             |
| `session_expired`                                                      | Actividad adicional, `identified_opportunity` | `uis/backoffice/lib/auth.js`, cuando `guard()` encuentra un token presente pero expirado/inválido; reason `token_expired`.                                                    |
| `backoffice_action_failed`                                             | `identified_opportunity`                      | Listeners globales `error` y `unhandledrejection` del cliente; solo módulo/acción/clase fija, sin texto de excepción ni stack.                                                |
| `product_sku_lookup_performed`                                         | `identified_opportunity`                      | `GET /inventory/products/{id}` found; `not_found` sólo se emite si se proporciona `?warehouse=LA` o `?warehouse=ZGZ`, con dimensiones desconocidas en `null`.                 |
| `inbound_order_validation_failed` / `outbound_order_validation_failed` | `identified_opportunity`                      | Los endpoints producen eventos para SKU/almacén no coincidente, stock insuficiente y 422 de esquema; valores faltantes y referencias/tracking no se copian.                   |
| `supplier_record_created`                                              | `identified_opportunity`                      | Alta autenticada; ID de registro, país, primera categoría controlada y status. No incluye nombre, correo, tarifa, zona ni notas.                                              |
| `user_profile_updated`                                                 | `identified_opportunity`                      | Actualización autenticada, grupos de campos y HMAC del ID opaco; requiere `TRACKFLOW_TELEMETRY_HASH_KEY`; no incluye valores.                                                 |
| `incident_analysis_completed`                                          | `identified_opportunity`                      | Análisis CSV completado: hash HMAC del ID, conteos agregados y duración; requiere clave de hash y no expone filas ni contenido.                                               |
| `access_denied`                                                        | `identified_opportunity`                      | Middleware al responder HTTP 401/403; familia estática de ruta y reason_code, sin principal/URL completa.                                                                     |
| `api_request_slow`                                                     | `identified_opportunity`                      | Middleware al superar 1000 ms; ruta estática, método/status/duración.                                                                                                         |
| `api_request_failed`                                                   | `identified_opportunity`                      | Middleware para respuestas 5xx; clase fija `server_error`.                                                                                                                    |
| `api_validation_rejected`                                              | `identified_opportunity`                      | Manejador FastAPI de validación 422; sólo familia, método y código/grupo genérico.                                                                                            |
| `inventory_order_form_abandoned`                                       | `identified_opportunity`                      | `pagehide` en formularios inbound/outbound; orden, etapa, warehouse y bucket temporal, sin valores ingresados.                                                                |

### Métricas instrumentadas: actividad adicional

`PerformanceObserver` emite `web_vital_measured` para:

- `LCP` (`largest-contentful-paint`, `startTime`).
- `FCP` (entrada `paint`, `startTime`).
- `CLS` (suma/valor por entrada `layout-shift` sin input reciente).
- `INP` (duración de entradas `event` disponibles).
- `TTFB` (`responseStart` de la entrada `navigation`).

Las propiedades `page` y `route_family` salen de una tabla de rutas estáticas; no se envía la URL, query ni referrer. La disponibilidad depende del navegador y de las entradas Performance API soportadas; no todas las métricas se garantizan en todos los clientes.

### Eventos obligatorios y productores backend

Los **5 `mandatory`** del catálogo son `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, `direct_stock_edit_rejected` e `inventory_discrepancy_detected`. La API de inventario los produce después de commits: entradas/salidas, transición de stock debajo del mínimo, endpoint que rechaza explícitamente edición directa y conteo físico con `audit_id`. Los eventos validados se guardan en outbox; el forwarding opcional es inline y no garantiza entrega inmediata.

Cada SKU requiere `client_id` UUID estable (dimensión opaca de marca B2B, separada de `client_name`) y `minimum_stock` no negativo. El contrato de inventario conserva `LA`/`ZGZ` internamente; el productor mapea exclusivamente a `los_angeles`/`zaragoza`. La auditoría persiste unidades contadas, calculadas y delta, pero el evento solo se produce si hay discrepancia. El endpoint de edición directa devuelve 409 siempre y solo publica intento cuando el SKU y almacén existen. Los eventos no copian `reference`, carrier, destinatario ni `tracking_number`.

Los fallos 422 de órdenes se atribuyen por ruta, no por el contenido de error ni por valores del body; sus dimensiones desconocidas se envían como `null`. Los fallos de negocio conocidos usan reason codes estáticos. `not_found` SKU se instrumenta sólo con warehouse explícito; cliente, producto, categoría y cantidad permanecen `null`. Abandono requiere interacción y se suprime tras éxito; el envío sigue siendo best-effort y fallos de submit no se consideran éxito. El forwarding backend tiene backoff persistido, pero no hay worker periódico ni política operativa de reproceso de dead letters.

## Privacidad, límites y decisiones

La implementación se contrasta con `Briefing/briefing-hito-20-telemetry-desing` y los 23 contratos de `docs/telemetry/event-schemas.json` (21 eventos del plan más `web_vital_measured` y `session_expired`). El briefing pide `los_angeles`/`zaragoza`, agregación por cliente y exclusión del destinatario final.

- Nunca incluir PII ni secretos: email, password, token, nombre/contacto, texto libre, cuerpo de request o formulario, stack o mensaje de error.
- No incluir **carrier**, **recipient**, dirección, delivery instructions ni tracking number en eventos de inventario ni contexto copiado a logs.
- No transmitir pathname/query/referrer completos; `page` y `route_family` son valores estáticos.
- `inventory_list_viewed` no incluye nombre, SKU ni search term; el volumen se expresa como bucket.
- La cola activa es en memoria; tras retries fallidos el batch se conserva temporalmente en `sessionStorage` con límite y TTL. No es persistencia durable ni sincronizada entre pestañas. `sendBeacon` solo reporta si pudo encolar en el navegador, no un HTTP 200 confirmado.
- El outbox backend persiste eventos, deduplica por `eventId`, programa backoff y dead-letter. El worker periódico es un proceso separado que debe desplegarse/gestionarse por el operador; el API no lo inicia automáticamente. Las rutas administrativas requieren rol admin y no exponen payloads. No hay autenticación específica del receptor, retención ni dashboard.
- El esquema tiene 23 eventos, pero el plan especifica **21 base: 5 `mandatory` y 16 `identified_opportunity`**, más `web_vital_measured` y `session_expired`. La tabla de totales del plan sigue describiendo el catálogo base de 21.

## Verificación y prueba manual en DevTools

Las pruebas automatizadas deben ejecutarse con `./.venv/bin/python -m pytest -q` y `node --test uis/backoffice/tests/telemetry.test.cjs`; `git diff --check` revisa whitespace. Para comprobar manualmente el transporte:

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
