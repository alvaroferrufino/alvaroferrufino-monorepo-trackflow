# Diseño de telemetría para TrackFlow

**Rama de diseño:** `docs/telemetry-design-plan`
**Integración:** PR #22, mergeado en `main` (`ea4fdf6`).
**Alcance:** diseño y documentación; no se añadió instrumentación a la aplicación.

## Resultado final concreto

Antes de este diseño, el monorepo no tenía un catálogo común de señales para responder preguntas operativas sin recurrir a registros desestructurados o capturar más datos de los necesarios. La propuesta define qué eventos tendría sentido emitir, qué campos pueden contener, dónde se producirían y cómo entregarlos con límites de privacidad.

El resultado consta de `docs/telemetry/telemetry-plan.md`, que presenta el catálogo, las decisiones y el mapa de instrumentación, y `docs/telemetry/event-schemas.json`, que formaliza los contratos de los eventos como JSON Schema Draft-07. Son un plano para una implementación futura, no una plataforma activa ni prueba de que los eventos estén enviándose.

## Conceptos desde cero

- **Telemetría:** señales estructuradas sobre el funcionamiento o uso de un sistema, pensadas para análisis y decisiones. No debería ser una copia indiscriminada de solicitudes o datos de negocio.
- **Evento:** hecho puntual con nombre y atributos acotados, por ejemplo `outbound_order_created`.
- **Event Envelope:** envoltura común que identifica el evento, su fecha, versión y correlación, separada de sus propiedades específicas.
- **JSON Schema:** contrato legible por máquinas que describe estructura, tipos y restricciones de un JSON.
- **Allowlist:** lista cerrada de campos permitidos; lo que no aparece en ella no se envía.
- **PII:** información que identifica o puede identificar a una persona, como nombre, correo, teléfono o dirección.
- **`stream` y `batch`:** entrega pronta de un evento y entrega agrupada/diferida, respectivamente.
- **`throttle` y `debounce`:** límites para reducir eventos repetidos; uno limita la frecuencia y el otro espera a que cese una secuencia antes de emitir.

## Piezas y cómo se conectan

### `docs/telemetry/telemetry-plan.md`

Es la especificación principal, escrita para personas. Incluye contexto de TrackFlow, los **21 eventos**, sus categorías y prioridad, las Golden Rules, los campos permitidos por evento, reglas de privacidad, estrategia de entrega, límites de frecuencia y ubicaciones recomendadas para una instrumentación futura.

### `docs/telemetry/event-schemas.json`

Es la representación validable por herramientas. Usa Draft-07 y define el `Event Envelope` y las propiedades específicas de los eventos. Su `oneOf` enlaza el evento con uno de los 21 esquemas definidos. Las anotaciones de gobernanza no sustituyen la validación: el consumidor debe aplicar el contrato y el productor debe filtrar datos antes de encolar.

### Event Envelope

Cada evento lleva los campos comunes:

- `eventId`: UUID único, útil para deduplicación.
- `timestamp`: fecha/hora ISO 8601, emitida en UTC.
- `sessionId` y `userId`: identificadores opcionales y seudónimos/opacos; pueden ser `null`.
- `event_type`: nombre exacto del catálogo en `snake_case`.
- `schemaVersion`: versión del contrato, inicialmente `1.0`.
- `requestId`: identificador opaco de correlación opcional; nunca un token.
- `properties`: objeto de atributos permitidos para ese evento.

La envoltura es común y no debe convertirse en un contenedor de objetos arbitrarios de request o base de datos. `backoffice_action_failed` también define `properties.request_id`: es una propiedad específica opcional del contrato, no reemplaza `requestId` del envelope. Si ambos se usan, pueden compartir el mismo valor opaco; ninguno debe contener un token o URL sin filtrar.

### Las seis categorías y los 21 eventos

El catálogo tiene **5 `mandatory`** y **16 `identified_opportunity`**. `mandatory` señala señales consideradas necesarias para la primera release; `identified_opportunity` identifica oportunidades que pueden instrumentarse según prioridad.

| Categoría                               | Eventos                                                                                                                                                                                                                                                                        | Prioridad                                                                          |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------- |
| Inventario y operaciones de negocio (9) | `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, `direct_stock_edit_rejected`, `inventory_discrepancy_detected`, `inventory_list_viewed`, `product_sku_lookup_performed`, `inbound_order_validation_failed`, `outbound_order_validation_failed` | Los cinco primeros son `mandatory`; los otros cuatro son `identified_opportunity`. |
| Autenticación y acceso (3)              | `login_succeeded`, `login_failed`, `access_denied`                                                                                                                                                                                                                             | Los tres son `identified_opportunity`.                                             |
| Rendimiento y fiabilidad (2)            | `api_request_slow`, `api_request_failed`                                                                                                                                                                                                                                       | Ambos son `identified_opportunity`.                                                |
| Errores y validación (2)                | `api_validation_rejected`, `backoffice_action_failed`                                                                                                                                                                                                                          | Ambos son `identified_opportunity`.                                                |
| Navegación y flujos (2)                 | `backoffice_module_opened`, `inventory_order_form_abandoned`                                                                                                                                                                                                                   | Ambos son `identified_opportunity`.                                                |
| Otros módulos de backoffice (3)         | `supplier_record_created`, `incident_analysis_completed`, `user_profile_updated`                                                                                                                                                                                               | Los tres son `identified_opportunity`.                                             |

### Mapa futuro de instrumentación

El plan asigna responsabilidades para evitar eventos duplicados y mantener la fuente de verdad en el lugar correcto:

- **Backend/API:** los eventos de negocio que representan escrituras se emitirían desde el límite de ruta/servicio una vez confirmada la persistencia. Ejemplos: órdenes inbound/outbound, altas de proveedores y actualización de perfil. Los rechazos de validación se registrarían con códigos controlados, sin valores enviados.
- **Middleware:** señales transversales como duración, fallos HTTP y correlación de solicitudes pertenecen a middleware/API común, usando familias de rutas estáticas, no URLs completas.
- **Frontend/backoffice:** hitos de interfaz como apertura de módulos, visualización de listas, acciones que fallan o abandono confirmado de formularios. La UI no debe duplicar hechos de negocio autoritativos que corresponden al backend.
- **Casos aún no implementados:** el plan advierte que no hay rutas existentes para algunas señales, como discrepancias físicas o rechazo de edición directa de stock. Se deben conectar a una futura operación real, no inventar endpoints para aparentar instrumentación.

## Decisiones, trade-offs y fuera de alcance

- **Allowlist cerrada:** cada esquema usa `additionalProperties: false`. Los productores deben seleccionar únicamente propiedades autorizadas; cuerpos de request, headers, URLs con query, texto libre, excepciones y datos completos no se copian al evento.
- **`null`, no `""`:** dimensiones e IDs _nullable_ sin valor aplicable o aún no resuelto se representan con `null`, no con cadena vacía ni valores inventados. Esto importa en validaciones inbound/outbound que pueden fallar antes de identificar SKU, cliente, almacén o cantidad. Los IDs no nulos deben ser opacos y no vacíos.
- **Validación inbound/outbound:** un rechazo de creación puede ocurrir antes de resolver dimensiones; se emiten las conocidas y válidas y se usa `null` para las restantes. Se excluyen body y valores de campos. El catálogo también contempla fallos genéricos de validación de API; no se deben confundir con las señales específicas de órdenes.
- **País y almacén son dimensiones distintas:** el dominio de proveedores usa `USA`/`Spain`, tal como `services/api/models.py`; inventario usa `los_angeles`/`zaragoza`, de donde se deriva país de forma determinista (US/Spain). No se aceptan países independientes que contradigan el almacén ni se reemplazan IDs de almacén por códigos de país.
- **Dos niveles de correlación:** `requestId` del envelope es la correlación común. `properties.request_id` de `backoffice_action_failed` es parte de su contrato específico y puede coexistir; no son intercambiables por definición.
- **`stream` frente a `batch`:** hechos de negocio ya confirmados, riesgos de acceso y fallos/latencia operativa se proponen en `stream` por su urgencia. Señales de adopción y patrones agregables se proponen en `batch`, con descarga acotada. Telemetría no debe retrasar ni revertir una operación de negocio.
- **`throttle` y `debounce`:** las listas y aperturas repetidas se limitan; búsquedas por escritura esperan al final de la interacción; fallos críticos o hechos ya confirmados no se deben perder por una regla de frecuencia. La telemetría no sustituye controles de seguridad ni alertas de dominio.
- **Exclusión estricta:** transportista y destinatario/consumidor final están fuera del alcance de inventario. No se incluyen nombre/ID del carrier, identidad o contacto del destinatario, dirección, instrucciones, tracking ni datos de entrega. También se excluyen credenciales, tokens, emails, teléfonos, direcciones, CSV cargados, datos de formulario, IP, user-agent, URL completa y trazas/excepciones sin filtrar.
- **No es libro contable ni auditoría:** la telemetría es señal analítica; stock, auditoría, autenticación y entrega de alertas siguen teniendo sus propios sistemas autoritativos.
- **Solo diseño:** no se modificaron `services/`, `uis/` ni otros módulos de aplicación para añadir emisores; no se desplegó colector ni se atribuye emisión de eventos en producción.

## Diagrama y lectura paso a paso

```text
[Operación API o acción visible]
              |
              v
 [Productor backend / middleware / UI]
              |
    filtra por allowlist y redacción
              v
       [Event Envelope]
              |
       Draft-07 valida
              v
       [stream o batch]
              |
              v
  [consumo analítico futuro]
```

La operación produce un hecho o hito; el productor prepara solo los atributos autorizados y elimina PII antes de encolar. El envelope le da forma común y el esquema comprueba nombres, tipos y restricciones. Luego el modo de entrega define urgencia. El diagrama representa el diseño, no componentes ya desplegados.

## Cómo comprobar y cómo interpretar

La verificación documentada comprende tres controles complementarios:

1. **JSON Schema Draft-07:** validar el documento JSON y comprobar que su meta-esquema indica Draft-07. Luego validar eventos de ejemplo para los casos válidos e inválidos, incluyendo nombres de evento, propiedades extra, enums y valores nulos.
2. **Paridad del catálogo:** comparar la lista de `event_type` de los esquemas con la tabla del plan: deben ser exactamente **21**, sin faltantes ni sobrantes, y conservar los conteos de **5 `mandatory`** y **16 `identified_opportunity`**.
3. **Integración Git:** el diseño se fusionó a `main` mediante PR #22; `ea4fdf6` es el merge observado y `d3ca285` contiene el ajuste final de convenciones del esquema.

Estos controles verifican la especificación y su integración documental. No prueban emisores de eventos, transporte, retención, paneles ni comportamiento en producción, porque la tarea no implementó esos componentes.

En la preparación del diseño se validó el esquema Draft-07 y la paridad del catálogo; los resultados reportados fueron correctos para los 21 eventos y sus dos clasificaciones. El merge en `main` es evidencia separada de integración. No es una ejecución nueva de pruebas de aplicación.

## Aprendizajes concretos

- Un catálogo de eventos es un contrato de datos y una lista de decisiones, no solo nombres para logs.
- La allowlist debe aplicarse en el productor antes de enviar; filtrar tarde deja expuestos datos innecesarios en colas y otros sistemas.
- `null` expresa ausencia de manera distinta de `""`; acordar esa diferencia evita esquemas ambiguos.
- Las dimensiones requieren semántica: país del proveedor y ubicación del almacén no son la misma cosa.
- Un identificador de correlación común puede coexistir con propiedades específicas si se documenta cuál es la fuente y el alcance.
- `stream`, `batch`, `throttle` y `debounce` se eligen por el valor operativo y el riesgo de perder/repetir señales.
- Telemetría segura excluye datos sensibles por diseño; no depende de que un consumidor prometa ignorarlos.
- Una especificación validada no equivale a instrumentación ejecutada; hay que comunicar con claridad el límite entre plano y sistema.

## Preguntas de entrevista

**¿Para qué sirve el Event Envelope?**

**Respuesta sencilla:** es una etiqueta común que permite saber qué pasó, cuándo y cómo relacionarlo con una solicitud.

**Respuesta profesional:** normaliza metadatos transversales como `eventId`, `timestamp`, `event_type` y `schemaVersion`, separándolos de las propiedades específicas y permitiendo validación y deduplicación consistentes.

**¿Por qué cerrar `properties` con `additionalProperties: false`?**

**Respuesta sencilla:** para que no se cuele por accidente un dato que nadie aprobó.

**Respuesta profesional:** limita la superficie de datos emitidos a una allowlist conocida; reduce cardinalidad y riesgo de PII o secretos, siempre que el productor también aplique el filtrado antes del transporte.

**¿Qué diferencia hay entre `stream` y `batch`?**

**Respuesta sencilla:** uno llega pronto y otro se junta con otros para enviarse después.

**Respuesta profesional:** son políticas de entrega asociadas a urgencia y tolerancia a demora; los hechos de negocio confirmados requieren entrega pronta y fiable, mientras señales de adopción pueden agruparse con límites definidos.

**¿Qué demuestra que el plan se fusionó?**

**Respuesta sencilla:** demuestra que la documentación del diseño quedó integrada; no que la aplicación ya emita eventos.

**Respuesta profesional:** PR #22 y el merge `ea4fdf6` acreditan integración documental en `main`; la implementación y validación de productores/transporte quedan fuera de este alcance.
