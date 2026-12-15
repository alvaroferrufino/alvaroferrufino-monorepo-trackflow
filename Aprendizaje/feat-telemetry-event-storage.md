# Almacenamiento de eventos de telemetría

**Nombre de la rama:** `feat/telemetry-event-storage`

**Commit de implementación:** `e025802`, enviado a `origin/feat/telemetry-event-storage`.

**Alcance:** persistencia de los lotes que llegan a FastAPI; no cambia el modelo Pydantic ni el frontend.

## Resultado final concreto

El proyecto añade una tabla append-only en Supabase para conservar eventos de telemetría que llegan por `POST /telemetry/events`. Antes, el intake validaba y persistía los eventos en `TelemetryOutbox`, una cola pensada para reintentos y forwarding. Ahora, los eventos válidos enviados a ese endpoint también se guardan en `public.telemetry_events`, una fila por evento. Si un elemento del lote es inválido, se rechaza solo ese elemento y los demás pueden continuar.

La tabla no sustituye al outbox de los productores internos: `inventory_service.py` sigue llamando a `publish_event`, que conserva esos eventos en `TelemetryOutbox`. Son dos flujos distintos. La nueva tabla recibe los lotes HTTP; el outbox sigue gestionando los eventos internos y su entrega opcional.

## Conceptos desde cero

- **Telemetría:** señales ordenadas sobre el funcionamiento o uso de un sistema, por ejemplo una vista de inventario o una medición de rendimiento. No es una copia completa de cada solicitud ni de los datos de negocio.
- **Base de datos y tabla:** una base de datos organiza información; una tabla la presenta en filas y columnas, como una hoja de cálculo con reglas más estrictas.
- **Fila y columna:** cada fila representa un evento; las columnas guardan sus campos comunes.
- **Índice:** estructura auxiliar que permite localizar filas más deprisa, como el índice de un libro. No crea una copia independiente del evento.
- **GIN:** tipo de índice de PostgreSQL útil para buscar dentro de documentos JSONB, por ejemplo por una clave de `tags`.
- **JSONB:** formato de PostgreSQL para guardar y consultar objetos JSON.
- **RLS:** seguridad a nivel de fila. PostgreSQL comprueba políticas para decidir qué filas puede leer o escribir cada rol; `FORCE ROW LEVEL SECURITY` también aplica RLS al propietario, salvo roles administrativos que la omiten.
- **Inmutabilidad / append-only:** los eventos se añaden, pero no se corrigen ni borran mediante `UPDATE` o `DELETE`. Aquí también se deniega `TRUNCATE` a los roles de aplicación.
- **Lote laxo:** el contenedor exige una lista `events`, pero sus elementos llegan como datos sin validar individualmente por FastAPI. Así, un elemento defectuoso no produce un 422 que descarte el lote entero.
- **Validación por evento:** se revisa cada elemento contra `TelemetryEvent` y el contrato de propiedades. El elemento que falla suma a `rejected`; no detiene la revisión de los siguientes.
- **Inserción masiva (bulk insert):** una sola sentencia SQL inserta varias filas, en vez de enviar una sentencia por evento.
- **Allowlist:** lista cerrada de claves permitidas. Una clave ajena al contrato no se guarda.
- **Migración:** archivo SQL versionado que describe un cambio de estructura o permisos para aplicarlo de forma repetible y revisable.
- **Outbox:** bandeja persistente de eventos pendientes de entrega; guarda el evento y el estado de sus intentos de envío.

## Piezas y cómo se conectan

### Contrato y ocho columnas

Se reutiliza `TelemetryEvent` tal como estaba. La tabla tiene exactamente ocho columnas:

| Columna de Supabase | Origen o significado |
| ------------------- | -------------------- |
| `event_id`          | `eventId`, como UUID único del evento. |
| `event_type`        | Tipo del evento, por ejemplo `inventory_list_viewed`. |
| `timestamp`         | Fecha/hora del evento, almacenada como `TIMESTAMPTZ`. |
| `service`           | Identificador fijo `trackflow-api`. |
| `schema_version`    | `schemaVersion` del contrato. |
| `session_id`        | `sessionId`, opcional. |
| `user_id`           | `userId`, opcional. |
| `tags`              | `properties` del evento, como objeto `JSONB`. |

`requestId` no se guarda: se acordó omitirlo para conservar las ocho columnas solicitadas. `service` tampoco se toma del payload; la API lo establece como `trackflow-api` y la base de datos comprueba ese valor.

### Migraciones, índices y seguridad

`services/api/migrations/20261215_001_create_telemetry_events.sql` crea la tabla, la clave primaria, restricciones para el objeto JSON y la allowlist, los índices y la configuración inicial de RLS. `services/api/migrations/20261215_002_restrict_telemetry_event_writes.sql` retira el acceso directo de `service_role`, elimina la política de inserción anterior y añade la restricción del valor fijo de `service`.

Los tres índices de consulta pedidos son B-tree sobre `timestamp`, B-tree sobre `event_type` y GIN sobre `tags`. PostgreSQL también mantiene un índice único para la clave primaria `event_id`; por eso aparecen cuatro índices físicos al contar ese índice implícito.

La verificación en Supabase encontró RLS habilitado y forzado, ningún trigger y ninguna política después de la segunda migración. `service_role`, `anon` y `authenticated` no tienen permisos sobre la tabla. El usuario de conexión `postgres` puede leer e insertar, pero no tiene permisos de `UPDATE`, `DELETE` ni `TRUNCATE`; es el propietario administrativo y puede omitir RLS, por lo que no se presenta como un rol ordinario de aplicación.

La base de datos comprueba que `tags` sea un objeto y que cada tipo de evento use únicamente las claves permitidas y las claves requeridas. Se compararon las restricciones desplegadas con el JSON Schema para los 23 tipos: coincidieron las allowlists y las claves requeridas. La API aplica además las reglas de valores, tipos y enums del contrato antes de insertar.

Para los eventos de inventario, las dimensiones aprobadas incluyen `warehouse`, `client_id`, `product_id`, `product_category` y `quantity`. Los valores de almacén son `los_angeles` y `zaragoza`; no se añaden dimensiones de transportista ni datos personales de destinatarios.

### Endpoint y recorrido de un lote

`services/api/routes/telemetry.py` recibe `{"events": [...]}` mediante un contenedor con `events: list[Any]`, no mediante `list[TelemetryEvent]`. Para cada elemento, llama a `TelemetryEvent.model_validate(item)` dentro de `try/except ValidationError`; después valida `properties` contra el esquema. Si el elemento falla, aumenta `rejected` y sigue con el siguiente.

La API transforma cada evento válido a las ocho columnas y construye una sola sentencia `INSERT ... VALUES (...), (...)`. Usa `ON CONFLICT (event_id) DO NOTHING` para no insertar dos veces el mismo ID. El número `stored` refleja las filas realmente insertadas. La respuesta normal es HTTP 200 con:

```json
{"received": N, "stored": M, "rejected": R}
```

`received` cuenta todos los elementos del arreglo, `stored` los que se insertaron y `rejected` los que no pasaron la validación. Un error de persistencia no se presenta como éxito: la ruta puede responder HTTP 503.

### Relación con el backoffice y el outbox

El backoffice envía los lotes a `/api/telemetry/events`; el proxy de `uis/proxy-server.js` elimina el prefijo `/api` y los dirige a `/telemetry/events` en FastAPI. El cliente de telemetría mira `response.ok`, así que la respuesta HTTP 200 con contadores conserva la compatibilidad.

Las pruebas del cliente simulan acciones como registrar una vista de inventario, agrupar 20 eventos, filtrar propiedades y usar `sendBeacon`; las pruebas del proxy comprueban la traducción de ruta. Esto acredita esos comportamientos automatizados, no una interacción manual de una persona en un navegador.

Los productores backend siguen otra ruta: `inventory_service.py` invoca `publish_event`, que valida y persiste el evento en `TelemetryOutbox` para su forwarding y reintentos. Ese outbox no se convierte automáticamente en una fila de `telemetry_events`; el alcance de esta entrega es el intake HTTP.

## Diagrama del recorrido

```text
[Acción del backoffice] -> [cola y lote]
                               |
                               v
                    POST /api/telemetry/events
                               |
                         [proxy /api]
                               |
                               v
                  POST /telemetry/events
                               |
                 [validar cada elemento]
                     /             \
              inválido             válido
                 |                    |
           rejected += 1       [una sentencia SQL]
                                      |
                                      v
                         public.telemetry_events

[Evento interno de inventario] -> publish_event -> TelemetryOutbox
```

## Decisiones tomadas y límites

- Mantener `TelemetryEvent` intacto evita cambiar el contrato compartido con productores anteriores.
- No modificar `uis/` preserva el cliente existente; el proxy y el cliente solo se comprobaron mediante sus pruebas.
- Se eligieron ocho columnas; `requestId` se excluyó y `service` se fijó en el servidor.
- La validación ocurre tanto en el productor como en el receptor: la allowlist del navegador minimiza lo enviado, y la API es la frontera autoritativa.
- Se retiró el permiso directo de `service_role` para que una escritura normal no pueda saltarse la validación por evento. El propietario `postgres` sigue siendo una excepción administrativa.
- Los eventos internos siguen usando `TelemetryOutbox`; fusionar ese flujo con la nueva tabla no formó parte de esta rama.
- No se construyeron dashboards, consultas analíticas, reglas de retención ni garantías de entrega externa. Tampoco se rediseñó el catálogo ni se cambió la tabla outbox.
- `Aprendizaje/` es documentación formativa separada del commit de implementación; estas notas no alteran el código del producto.

## Verificación y evidencia

- La suite API ejecutada tras los cambios terminó con **85 pruebas aprobadas**.
- Las pruebas de telemetría del backoffice y del proxy terminaron con **15 pruebas aprobadas**. Comprueban agrupación, allowlists, envío y la ruta que llega a FastAPI.
- `git diff --check` y `git diff --cached --check` terminaron limpios en la revisión.
- La comparación con `main` no mostró cambios en `uis/` ni en `services/api/telemetry_models.py`.
- En Supabase se verificaron las ocho columnas, los tres índices solicitados, las restricciones, RLS, políticas, triggers y permisos. También se probaron inserciones con `service` incorrecto y con una clave extra en `tags`; ambas fueron rechazadas por la base.
- Se envió un lote mixto real: un `inventory_list_viewed` válido y otro con la clave no permitida `unapproved_probe`. La respuesta exacta fue:

```json
{"received":2,"stored":1,"rejected":1}
```

La consulta posterior encontró el evento válido en Supabase y no encontró el inválido. Otras pruebas sintéticas previas verificaron filas de tipo `inventory_list_viewed` y `web_vital_measured`; al ser append-only, esas filas de prueba permanecen. No contienen IDs de usuario ni datos de destinatarios.

El commit de implementación es `e025802`, enviado a `origin/feat/telemetry-event-storage`. El commit no contiene `Aprendizaje/`, `uis/` ni `services/api/telemetry_models.py`; esta nota y el resumen de presentación son documentación formativa aparte.

## Aprendizajes concretos

- Recibir una lista entera como si todos sus elementos fueran correctos hace que un único error pueda bloquear información útil; validar elemento por elemento permite aislar el fallo.
- Una inserción masiva reduce viajes a la base de datos y hace explícito que los eventos válidos del lote se escriben juntos.
- JSONB facilita consultas flexibles, pero necesita un contrato cerrado para evitar que `tags` se convierta en un cajón de propiedades arbitrarias.
- RLS, permisos SQL y validación de la API resuelven problemas distintos: RLS controla acceso a filas, los permisos limitan operaciones y la API comprueba el contenido recibido.
- Un índice acelera búsquedas, pero añade estructura que PostgreSQL debe mantener al insertar; GIN es útil para documentos JSON, no sustituye una política de retención.
- Una tabla append-only protege frente a cambios rutinarios, pero no convierte un rol propietario en un usuario sin privilegios administrativos.
- Outbox y tabla de almacenamiento tienen propósitos diferentes: una gestiona reintentos de entrega; la otra conserva las filas del intake HTTP.
- Las pruebas automatizadas y una consulta real a la base son evidencias distintas y complementarias.

## Glosario breve

- **FastAPI:** herramienta de Python para construir servicios HTTP.
- **HTTP 200:** respuesta que indica que la solicitud se procesó; aquí los contadores explican qué ocurrió con cada elemento.
- **PostgreSQL / Supabase:** motor de base de datos relacional y servicio gestionado donde está alojada la tabla.
- **B-tree:** índice general para localizar valores ordenados, como fechas o tipos de evento.
- **GIN:** índice invertido para buscar claves o valores dentro de estructuras JSONB.
- **RLS forzado:** reglas de acceso por fila que se aplican también al propietario, salvo roles que pueden omitirlas.
- **Bulk insert:** una operación SQL que agrega varias filas.
- **Outbox:** bandeja persistente que conserva eventos y su estado de entrega.
- **Inmutable:** no editable ni borrable mediante las operaciones ordinarias autorizadas.

## Preguntas de entrevista

**¿Por qué aceptar un lote laxo?**

**Respuesta sencilla:** para que un elemento mal formado no tire a la basura los demás.

**Respuesta profesional:** el endpoint valida cada elemento por separado, contabiliza rechazos y persiste los válidos con una única sentencia multi-fila.

**¿Qué garantiza un índice GIN en `tags`?**

**Respuesta sencilla:** hace más rápidas algunas búsquedas dentro de las propiedades JSON.

**Respuesta profesional:** proporciona una estructura de indexación para operadores sobre JSONB; no valida el contenido ni define qué datos deben conservarse.

**¿Qué diferencia hay entre `TelemetryOutbox` y `telemetry_events`?**

**Respuesta sencilla:** el outbox organiza reintentos de envío; la nueva tabla guarda los eventos que llegan al endpoint.

**Respuesta profesional:** son destinos con propósitos y productores distintos; en esta rama los publicadores internos no se redirigieron automáticamente a la tabla nueva.

## Cierre

`feat/telemetry-event-storage` añade persistencia controlada para lotes HTTP de telemetría, con validación individual, restricciones en Supabase y una sola operación de inserción por lote válido. El cambio conserva el modelo y el frontend anteriores, y deja explícito que el almacenamiento del endpoint y el forwarding interno por outbox son flujos relacionados, pero no intercambiables.
