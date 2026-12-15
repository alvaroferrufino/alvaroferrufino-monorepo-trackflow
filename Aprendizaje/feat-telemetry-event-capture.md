# Captura de eventos de telemetría

**Nombre de la rama:** `feat/telemetry-event-capture`
**Integración:** PR #23, mergeado en `main` (`6f9afda`).
**Alcance:** contrato, captura frontend, intake FastAPI, outbox SQL y flujos de inventario; no incluye dashboards analíticos.

## Resultado final concreto

El proyecto llevó el diseño de telemetría de TrackFlow desde un catálogo documental hasta una ruta de captura funcional. El sistema reúne tres responsabilidades: un servicio JavaScript que prepara y envía eventos del backoffice, un intake FastAPI que valida y persiste los lotes, y productores conectados a flujos de inventario y de interfaz.

El contrato tiene 23 tipos: los 21 del plan original más `web_vital_measured` y `session_expired`. Los cinco eventos `mandatory` de inventario cuentan con productores backend. Otros eventos de oportunidad se emiten solo cuando existe un flujo real conectado; por tanto, disponer de un esquema no significa que ese evento ya se produzca.

La API guarda eventos aceptados en un outbox SQL y deduplica por `eventId`. Puede reenviarlos a un destino externo si se configura `TRACKFLOW_TELEMETRY_FORWARD_URL`. La respuesta exitosa del intake confirma que los eventos nuevos se persistieron; no confirma que el destino externo los haya recibido ni que existan paneles de análisis.

## Conceptos desde cero

- **Evento:** registro estructurado de algo que ocurrió, como crear una orden o medir una métrica de carga.
- **Event Envelope:** conjunto de campos comunes que identifica el evento, su fecha, versión y correlación.
- **Allowlist:** lista cerrada de propiedades permitidas para un evento; las claves no autorizadas se descartan.
- **Outbox:** tabla persistente que conserva eventos pendientes de entrega y su estado de reintentos.
- **Deduplicación:** reconocimiento de un evento ya recibido mediante su `eventId`, para evitar guardar copias ante reenvíos.
- **Dead letter:** estado terminal para un evento cuyo envío falló después de agotar sus intentos automáticos.
- **`sendBeacon`:** mecanismo del navegador para intentar enviar datos al salir de una página; no permite al código comprobar una respuesta HTTP.

## Piezas y cómo se conectan

### Contrato y validación

`docs/telemetry/event-schemas.json` define la forma del envelope y las propiedades admitidas para cada tipo de evento. El intake valida los eventos contra el esquema Draft-07 antes de guardarlos y aplica controles adicionales para las reglas de inventario. Esto protege también la frontera del servidor: no depende únicamente de que el cliente filtre bien sus datos.

La forma general es:

```text
{
  "eventId": "...",
  "timestamp": "...",
  "event_type": "...",
  "schemaVersion": "1.0",
  "properties": { "...": "..." }
}
```

Los identificadores de usuario y sesión son opacos y opcionales. Un evento no debe transportar tokens, datos de formulario, direcciones, información del destinatario, transportista, tracking, texto libre ni mensajes de error.

### Intake FastAPI y outbox

`services/api/routes/telemetry.py` implementa `POST /telemetry/events`. Recibe un lote, valida sus elementos, omite duplicados por `eventId` y persiste los nuevos en `TelemetryOutbox`, definido en `services/api/telemetry_models.py`. La respuesta informa cuántos eventos nuevos se aceptaron.

Si está configurado `TRACKFLOW_TELEMETRY_FORWARD_URL`, el intake también intenta reenviar eventos al destino. Ese forwarding es opcional: un fallo externo no debe deshacer la persistencia del evento. El outbox registra los intentos y la próxima fecha disponible para reintentar.

### Reintentos y operación del outbox

El forwarding usa backoff exponencial: espera 1 segundo antes del primer reintento, aumenta la demora hasta un máximo de 1 hora y limita el proceso a 8 intentos. Al agotarlos, el evento queda en `dead_letter` para revisión.

`services/api/telemetry_worker.py` ofrece un proceso periódico independiente, con opciones `--interval` y `--once`. FastAPI no lo inicia automáticamente: el operador debe ejecutar y gestionar ese worker si necesita reintentos periódicos sin tráfico entrante.

Las rutas administrativas permiten consultar metadatos de dead letters y reencolar IDs seleccionados. Requieren rol de administrador; la consulta no devuelve el payload y limita el tamaño de los lotes. La ruta de reintento puede disparar un envío inmediato si hay destino configurado.

### Servicio de captura del backoffice

`uis/backoffice/lib/telemetry.js` expone `window.TrackFlowTelemetry.track(eventType, properties)`. Centraliza el envelope, la validación del tipo, el filtrado de propiedades, la cola temporal y el transporte. La configuración de endpoint está en `uis/backoffice/lib/telemetry-config.js`; por defecto apunta a `http://localhost:8000/telemetry/events`.

- El servicio filtra las propiedades con la allowlist antes de poner el evento en cola.
- Envía un lote al reunir 20 eventos o al cumplirse 10 segundos.
- Si un envío `fetch` falla, realiza hasta 3 reintentos adicionales, con esperas de 250, 500 y 1000 ms.
- Si esos intentos fallan, puede conservar hasta 100 eventos filtrados en `sessionStorage` durante 24 horas. Es almacenamiento temporal por pestaña, no persistencia durable.
- Al ocultar o abandonar la página intenta vaciar la cola con `sendBeacon`. El navegador no comunica al servicio si el servidor respondió correctamente; un intento aceptado por Beacon no es garantía de entrega.

El envelope del navegador incluye UUID, fecha, versión y el tipo de evento. El `userId` puede usar el `sub` opaco del token; el `sessionId` es seudónimo y cambia si cambia el usuario autenticado. El token no se incluye en el evento. El `requestId` generado en frontend no garantiza correlación con un identificador creado por la API.

### Productores conectados

La integración conecta eventos a operaciones existentes, en vez de inventar actividad para completar el catálogo:

- **Inventario backend (`mandatory`):** `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, `direct_stock_edit_rejected` e `inventory_discrepancy_detected`. Se producen alrededor de las operaciones correspondientes y, cuando aplica, después de confirmar la persistencia.
- **Backoffice y autenticación:** apertura de módulo, inicio de sesión exitoso o fallido, expiración de sesión, vista de inventario y errores globales controlados.
- **API y operaciones:** búsqueda de SKU, validaciones de órdenes, alta de proveedor, actualización de perfil, análisis de incidencias, denegaciones de acceso, peticiones lentas o fallidas, y abandono de formularios conectado a la interfaz.
- **Rendimiento de frontend:** `PerformanceObserver` puede emitir `web_vital_measured` para LCP, FCP, CLS, INP y TTFB cuando el navegador ofrece las entradas necesarias.

Los datos de inventario usan dimensiones de almacén controladas (`los_angeles` y `zaragoza`) y un `client_id` opaco. Los eventos de discrepancia solo se emiten ante una diferencia. Para ciertos identificadores de análisis y perfil se usa HMAC cuando está configurada `TRACKFLOW_TELEMETRY_HASH_KEY`; no se envían los valores originales.

## Diagrama y lectura paso a paso

```text
[Acción de interfaz o cambio de inventario]
                  |
                  v
 [Productor frontend o backend]
       | allowlist / datos acotados
       v
     [Event Envelope]
       |                         |
       | frontend                 | backend
       v                         v
 [cola y batch]          [validación FastAPI]
       |                         |
       +------ POST /telemetry/events
                                 |
                                 v
                    [validar + deduplicar]
                                 |
                                 v
                         [outbox SQL]
                                 |
                    forwarding opcional
                                 |
                 [reintentos / dead letter]
```

Primero, un productor prepara solo los campos aprobados. El cliente agrupa eventos antes de enviarlos; la API vuelve a validar, deduplica y persiste. Si hay un destino externo, el outbox registra el resultado del forwarding y permite reintentar con el worker. Cada etapa tiene límites propios: ni la cola del navegador ni el forwarding convierten el sistema en una plataforma analítica.

## Decisiones clave y límites

- **Filtrar en cliente y validar en servidor:** la allowlist frontend reduce datos innecesarios, mientras que la validación backend protege el contrato aunque un productor falle.
- **Persistir antes de depender del destino:** el outbox separa la aceptación del evento de la disponibilidad del receptor; los fallos de forwarding no deben confundirse con pérdida del registro ya guardado.
- **Reintento acotado y worker externo:** el backoff evita insistir continuamente, el límite de intentos evita ciclos infinitos y el worker periódico se gestiona como proceso aparte.
- **No confundir catálogo con cobertura:** el contrato define 23 tipos; cada uno necesita un productor conectado a una operación real para emitirse.
- **Privacidad por diseño:** se excluyen PII, secretos y detalles de entrega. Algunos IDs se seudonimizan con HMAC; no se copian cuerpos de solicitud ni texto de errores.
- **Best-effort en navegador:** `sessionStorage` puede no estar disponible y `sendBeacon` no confirma el resultado HTTP. La entrega frontend no equivale a una garantía durable.
- **No es sistema contable ni auditoría completa:** la telemetría sirve para análisis operativo; no sustituye inventario, auditoría de negocio, alertas ni registros autoritativos.
- **Fuera de alcance:** dashboards, consultas analíticas, retención definida, garantía de entrega al destino, gestión automática del worker y evidencia de una prueba manual de Network con respuesta HTTP.

## Verificación y evidencia

El merge `6f9afda` integra la rama en `main` mediante el PR #23. La documentación de la rama registra pruebas para el intake y el servicio frontend; el resumen de integración recoge 36 pruebas frontend y 68 backend más 12 subtests aprobados. Esos números son evidencia histórica del PR, no una ejecución realizada al redactar esta nota.

Los comandos documentados para repetir las comprobaciones son:

```text
./.venv/bin/python -m pytest -q
node --test uis/backoffice/tests/telemetry.test.cjs
```

Las pruebas validan comportamientos del código, pero no demuestran que un destino externo esté disponible, que un worker se ejecute en producción, que la captura manual de Network se haya realizado ni que existan dashboards.

## Aprendizajes concretos

- Un evento necesita contrato, productor y ruta de entrega; tener el esquema es solo una de esas piezas.
- La persistencia en outbox evita atar la aceptación del evento a la disponibilidad del sistema receptor.
- Deduplicación y reintentos deben diseñarse juntos porque un reenvío puede llegar después de que el primer intento sí se haya procesado.
- Las allowlists reducen exposición, pero los valores y dimensiones también requieren validación.
- Un proceso worker con opciones operativas explícitas sigue necesitando despliegue y supervisión.
- Beacon y `sessionStorage` ayudan a recuperar envíos del navegador, pero no son una cola durable.
- Documentar qué productores existen y cuáles faltan evita presentar una implementación parcial como cobertura total.

## Preguntas de entrevista

**¿Qué problema resuelve un outbox?**

**Respuesta sencilla:** guarda los eventos para que un fallo temporal del destino no los borre.

**Respuesta profesional:** desacopla la persistencia del evento de su entrega externa, mantiene estado de intentos y permite reanudar el forwarding sin repetir la operación de negocio.

**¿Qué confirma un HTTP 200 de `POST /telemetry/events`?**

**Respuesta sencilla:** que la API aceptó y guardó los eventos nuevos; no que el dashboard ya los muestre.

**Respuesta profesional:** confirma el resultado del intake y la persistencia/deduplicación informada por la API; no acredita el procesamiento downstream ni la disponibilidad de consumidores analíticos.

**¿Por qué se necesitan validación en frontend y backend?**

**Respuesta sencilla:** el filtro del navegador evita enviar campos de más y el servidor vuelve a comprobar que el evento cumple el contrato.

**Respuesta profesional:** el filtrado del productor es una minimización preventiva; la validación del receptor es la frontera autoritativa para tipos, campos y restricciones.

## Cierre

`feat/telemetry-event-capture` conectó el diseño de telemetría con productores, captura frontend, intake FastAPI y almacenamiento con reintentos. El resultado permite recibir y conservar eventos con controles de privacidad y deduplicación, pero no debe confundirse con una plataforma de dashboards ni con entrega garantizada a un sistema externo.
