# Aprendizaje: contratos de serialización en TrackFlow

**PR:** [#20 — feat: serialization audit and implementation](https://github.com/alvaroferrufino/alvaroferrufino-monorepo-trackflow/pull/20) — fusionado en `main`.

## Resumen ejecutivo

El PR #20 auditó las respuestas HTTP de la API y añadió contratos de salida explícitos para las rutas de dominio. El problema no era que JSON fuese un formato incorrecto: el riesgo era que algunas rutas devolvieran diccionarios sin esquema o documentos de persistencia cuya forma podía cambiar, incluir datos no previstos y no quedar descrita con precisión en `/docs`.

La solución utiliza modelos Pydantic de respuesta como allowlists y los conecta a los endpoints existentes mediante FastAPI. Se cubrieron autenticación, cuentas, perfiles, proveedores, candidaturas y notas, inventario, gestor de incidencias y análisis CSV. Se conservaron las decisiones de compatibilidad, las respuestas sin cuerpo y el formato CSV. No se sustituyeron las bases de datos ni se rediseñaron los permisos.

La verificación registrada para el PR fue: **60 pruebas de API aprobadas**, tres comprobaciones HTTP con `TestClient` y OpenAPI con **27 paths y 39 operaciones de dominio**. Los smoke tests usaron almacenamiento temporal y no servicios externos. El informe técnico es `docs/serialization-audit.md`; esta nota explica las ideas y las decisiones para quien empieza desde cero.

## 1. El problema explicado desde cero

Una API permite que dos programas se comuniquen. Por ejemplo, una pantalla puede enviar `GET /inventory/products`; el servidor responde con un estado HTTP y un cuerpo, normalmente JSON. Un endpoint es esa combinación de ruta y operación, como `POST /records`.

El servidor suele guardar más información de la que necesita el cliente. Un documento de base de datos puede contener IDs internos, referencias, campos de auditoría o datos que se añadan en el futuro. Si la ruta devuelve ese documento sin filtrarlo, un cambio interno puede convertirse accidentalmente en un cambio público. Además, distintos endpoints pueden devolver formas diferentes para un mismo concepto.

**Serializar** significa convertir valores del programa —por ejemplo, un objeto o diccionario Python— en una representación que pueda viajar en una respuesta HTTP, como JSON. Pero que algo se pueda convertir a JSON no significa que sea una buena respuesta pública: también hay que decidir qué campos pertenecen al contrato.

Un **contrato de respuesta** contesta preguntas concretas: ¿qué campos hay?, ¿qué tipos tienen?, ¿qué relaciones se incluyen?, ¿qué se omite? El contrato ayuda al cliente a usar la API y al servidor a cambiar su implementación sin exponer automáticamente sus detalles internos.

## 2. Las piezas principales

### 2.1 Petición, endpoint y respuesta HTTP

FastAPI recibe el método y la ruta, valida parámetros y el cuerpo de entrada, ejecuta la función del endpoint y construye una respuesta. Por ejemplo, crear algo puede devolver `201 Created`; una operación de borrado puede terminar con `204 No Content`. El estado y el cuerpo son partes distintas de la respuesta.

Un flujo simplificado es:

```text
Cliente -- petición HTTP --> FastAPI / endpoint
								  |
								  v
						 servicio y persistencia
								  |
								  v
Cliente <-- estado + respuesta serializada
```

El endpoint puede obtener datos de TinyDB, SQLModel u otro servicio. El cliente no necesita recibir la estructura exacta usada para guardarlos: el servidor puede preparar una proyección de campos para transporte.

### 2.2 Modelos Pydantic de entrada y salida

Pydantic permite declarar estructuras con campos y tipos. Un modelo de entrada describe lo que la operación acepta; uno de salida describe lo que publica. No deben confundirse. El login necesita recibir una contraseña, pero la respuesta de login no debe reflejarla.

Un modelo de salida pequeño, por ejemplo `MessageResponse`, expresa que una operación devuelve `message: str`. Modelos como `RecordResponse`, `IncidentResponse` o `SKUInMovementResponse` expresan contratos más específicos para cada dominio. Al validar una respuesta, FastAPI puede convertir valores compatibles, detectar formas incompatibles y limitar la salida a los campos declarados según la configuración del modelo.

### 2.3 `response_model` como allowlist

En FastAPI, `response_model=Modelo` conecta el endpoint con su contrato de salida. Conceptualmente funciona como una lista permitida: el modelo nombra los campos que forman parte de la respuesta. Es preferible a confiar en que el diccionario de almacenamiento nunca crecerá con un campo sensible o accidental.

El modelo también alimenta OpenAPI. Así, `/docs` puede presentar el formato esperado de una operación, y los clientes pueden consultar una descripción más estable que una respuesta improvisada. Un `response_model` no reemplaza la lógica de negocio ni el control de acceso; limita y documenta el formato de salida.

### 2.4 Persistencia, DTO y proyección

TinyDB es una base documental ligera; SQLModel representa datos relacionales usando modelos Python y SQL. En ambos casos, la estructura persistida existe para que el servidor trabaje. Un **DTO** (objeto de transferencia de datos) representa lo que conviene enviar por la frontera HTTP.

Una **proyección** selecciona solo algunos campos de un objeto mayor. Por ejemplo, una respuesta de movimiento puede incluir un producto resumido (`SKUInMovementResponse`) y la entrada o salida pertinente, en vez de convertir y anidar todas las entidades relacionadas. Esto reduce acoplamiento y evita repetir IDs cuando ya se exponen en el objeto relacionado.

### 2.5 OpenAPI y `/docs`

OpenAPI es una descripción estructurada de rutas, parámetros, solicitudes y respuestas. FastAPI la genera a partir de la aplicación y de sus modelos. Swagger UI, disponible en `/docs`, presenta esa descripción de forma navegable. Por eso, mejorar un modelo puede beneficiar simultáneamente la validación en ejecución y la documentación que ve quien integra un cliente.

## 3. Qué se hizo en el PR y cómo funciona cada pieza

El alcance fue la aplicación `services.api.main:app` y los routers montados por ella. La auditoría contó **27 paths y 39 operaciones HTTP de dominio**; un path puede tener más de un método. Las rutas de documentación y el `HEAD` implícito no se cuentan como operaciones de dominio.

### 3.1 Autenticación, cuentas y perfiles

Las operaciones de contraseña usan `MessageResponse`, un contrato deliberadamente pequeño. El mensaje de recuperación conserva una respuesta genérica, para no comunicar si una cuenta existe. El login mantiene `TokenResponse` con `access_token` y `token_type`; el token funcional no implica agregar email, contraseña, hash ni usuario completo.

Se distinguen tres necesidades de identidad. `POST /users` usa `UserRegistered` y devuelve `id`, estado, rol y fecha de creación, pero omite el email recibido. `/auth/me` puede devolver el email de la identidad autenticada junto con un `ProfilePublic` limitado, porque se refiere a la cuenta de la sesión. Las rutas de consulta/actualización de usuarios usan `UserPublic` conforme a sus reglas de acceso. Los esquemas de salida no incluyen `hashed_password`.

Los perfiles siguen siendo una respuesta propia con campos explícitos; `user_id` es una referencia escalar, no una invitación a expandir y devolver la entidad de autenticación completa. Esta separación reduce exposición y evita que el modelo de perfil dependa de todos los campos del usuario.

### 3.2 Candidaturas y notas (`/records`)

Los records pueden contener datos personales y de selección. Las operaciones de lectura y escritura devuelven `RecordResponse`, que declara los campos de candidatura admitidos; la lista usa `RecordListResponse` con `data` y `total`. Las claves arbitrarias del documento persistido no se convierten automáticamente en campos de respuesta.

Los modelos de entrada también se cerraron frente a propiedades extra no declaradas, conservando los campos de compatibilidad documentados. La creación normaliza `status`/`stage` heredados en vez de aceptar cualquier clave. El `PATCH` se limita a los campos de estado/etapa previstos, mientras que `PUT` conserva su propósito de reemplazo dentro del conjunto permitido.

Las notas tienen un DTO propio, `NoteResponse` (`id`, `author`, `content`, `created_at`). Cuando se incluyen en un record, son la relación explícita prevista; no se anida el usuario autor ni el documento completo de persistencia. Los archivos se proyectan a `name`, `type`, `size` y `content_base64`, en vez de dejar pasar propiedades desconocidas.

### 3.3 Proveedores

Los proveedores ya tenían un esquema tipado `Supplier`. Se mantuvo la lista de campos del contrato existente y se hicieron explícitos los `response_model` en las rutas auditadas, sin devolver el documento TinyDB como objeto abierto. El modelo incluye información comercial como `contact_email`; que una salida esté tipada no decide por sí sola si cada ruta debe ser pública. Esa decisión de acceso queda separada.

### 3.4 Inventario y movimientos

Los productos siguen usando `SKUResponse`. Para movimientos se definió una proyección SKU específica y mínima: `id`, `name`, `sku`, `category`, `warehouse` y `current_stock`. Así el cliente recibe contexto suficiente sin serializar el ORM completo ni duplicar `sku_id` dentro de la entidad de movimiento y del SKU relacionado.

Las respuestas individuales de creación de entrada/salida mantienen referencias como `sku_id` y `user_uuid` por compatibilidad con consumidores existentes. El listado de movimientos usa modelos tipados que representan el tipo de movimiento y su relación correspondiente, no dos entidades completas a la vez. `user_uuid` puede aparecer como campo opcional si existe: el trabajo no lo eliminó. Su minimización y la autorización del listado anónimo son decisiones pendientes de una revisión de privacidad/acceso independiente.

### 3.5 Incidentes y análisis CSV

El gestor de incidencias incorpora `IncidentResponse` para creación, lista, lectura individual y cambio de estado. El esquema permite devolver los campos de negocio declarados y deja fuera usuario, claves foráneas y metadatos internos de TinyDB. `IncidentSummaryResponse` fija la forma de los conteos agregados, sin incluir los documentos que se contaron.

El endpoint de análisis CSV usa `IncidentAnalysisResponse`, con subestructura de resumen y campos para errores, categorías, estados y promedio nullable. El resultado comparte métricas y un identificador opaco; no devuelve filas completas del CSV como parte del resumen. La exportación es distinta: su respuesta contractual es CSV, con `text/csv` y encabezado de descarga, no un objeto JSON.

### 3.6 Respuestas sin cuerpo y protocolo CSV

Tres operaciones de borrado responden `204 No Content`. Ese código significa que la operación tuvo éxito y no debe incluir cuerpo. La exportación entrega CSV, no JSON. En estas cuatro rutas, `response_model=None` es una declaración intencional: no hay modelo JSON que validar, pero sí hay un contrato HTTP (estado/cuerpo vacío o tipo y encabezados del CSV).

## 4. Decisiones, motivos y límites

- **Allowlist en vez de bloquear solo secretos conocidos:** enumerar lo que se permite reduce el riesgo de que un campo nuevo de almacenamiento se publique sin revisión.
- **Modelos específicos por operación/relación:** el modelo de almacenamiento no es necesariamente el modelo apropiado para clientes. Proyecciones como `SKUInMovementResponse` hacen explícita esa diferencia.
- **Compatibilidad donde ya había consumidores:** se conservaron referencias de movimientos en respuestas individuales y se respetaron entradas históricas deliberadas. Un contrato más estricto no debe romper campos usados sin una decisión consciente.
- **Mensajes de recuperación genéricos:** la forma de la respuesta no revela si el email existe; esto limita la enumeración básica de cuentas.
- **Poca expansión de relaciones:** perfiles no anidan usuarios y notas no anidan autores completos. Esto disminuye exposición y acoplamiento.
- **Entrada y salida se revisan por separado:** cerrar una respuesta no basta si un payload entrante admite claves arbitrarias; al mismo tiempo, no se impuso una política única que rompa el comportamiento histórico de incidentes.
- **Contrato no equivale a autorización:** un DTO puede ocultar campos y aun así una ruta podría permitir a demasiadas personas acceder al documento. La auditoría de permisos es un trabajo diferente.
- **Compatibilidad no equivale a minimización completa:** `user_uuid` se conserva opcionalmente en movimientos; debe decidirse aparte si el consumidor lo necesita y quién puede verlo.
- **Sin rediseño de persistencia:** el PR ajusta la frontera HTTP, no introduce nuevas relaciones ORM, no migra TinyDB a SQL ni modifica la arquitectura de almacenamiento.
- **Sin servicios externos reales:** las comprobaciones descritas no prueban entrega de correo, uso de APIs externas ni despliegue productivo.

## 5. Cómo verificar que funciona

Desde la raíz del repositorio, la suite de API se ejecuta con el intérprete del proyecto:

```bash
.venv/bin/python -m pytest services/api/tests
```

Resultado registrado durante la Fase 3 del PR: **60 passed in 25.50s**. Es una evidencia de esa ejecución, no una promesa de que toda ejecución futura pase.

Además, se verificaron respuestas HTTP en proceso con `TestClient`, almacenamiento temporal y sin servicios externos:

1. `POST /users` con datos de prueba devolvió HTTP 201 y exactamente `id`, `is_active`, `role`, `created_at`; no devolvió email ni secretos.
2. `POST /auth/forgot-password` para una cuenta inexistente devolvió HTTP 200 y la clave `message`, manteniendo la respuesta genérica.
3. `GET /inventory/products` devolvió HTTP 200 y una lista JSON; la base aislada no tenía productos sembrados y por eso la lista estaba vacía.

La verificación OpenAPI registró 27 paths y 39 operaciones de dominio. Durante la inspección visual posterior se levantó temporalmente Uvicorn en el puerto 8000 para revisar `/docs`; ese servidor se detuvo y se eliminó el directorio temporal. Esa inspección visual no es una prueba adicional de permisos ni de comportamiento de todos los endpoints.

El inventario detallado, el baseline histórico de Fase 1, la matriz vigente y los límites de las comprobaciones se documentan en [`docs/serialization-audit.md`](../docs/serialization-audit.md). Las secciones históricas se identifican como baseline anterior a Fase 2 para no confundir recomendaciones antiguas con el contrato actual.

## 6. Glosario

- **API:** interfaz que permite a programas intercambiar solicitudes y respuestas.
- **Endpoint/ruta:** operación accesible por HTTP, identificada por método y camino, por ejemplo `GET /records`.
- **HTTP:** protocolo web de petición y respuesta; incluye estado, encabezados y, a veces, cuerpo.
- **JSON:** formato textual habitual para enviar objetos, listas, cadenas y números.
- **Serialización:** conversión de valores del programa a un formato de transporte.
- **Contrato de respuesta:** definición de campos, tipos, relaciones y omisiones de una salida pública.
- **Pydantic:** biblioteca que declara modelos y valida datos usando tipos de Python.
- **Modelo de entrada:** forma de los datos que el servidor acepta desde el cliente.
- **Modelo de salida:** forma de los datos que el servidor permite recibir al cliente.
- **`response_model`:** parámetro FastAPI que declara el esquema con el que se valida/documenta una respuesta.
- **DTO:** objeto de transferencia con campos adecuados para una frontera, como HTTP.
- **Allowlist:** lista explícita de lo permitido; contrasta con ocultar uno por uno campos prohibidos.
- **Proyección:** selección de una parte de una entidad, usada para crear una respuesta menor.
- **TinyDB:** base documental ligera utilizada por algunas áreas de la API.
- **ORM:** herramienta que representa tablas/filas como objetos; SQLModel integra modelos Python con SQL.
- **OpenAPI:** documento estructurado de rutas y esquemas que FastAPI genera.
- **Swagger UI (`/docs`):** interfaz navegable que presenta OpenAPI.
- **PII:** información que puede identificar o describir a una persona, como email o teléfono.
- **204 No Content:** respuesta HTTP exitosa que no incluye cuerpo.
- **CSV:** formato tabular de texto; no es JSON y requiere su propio tipo de contenido.
- **Smoke test:** comprobación breve de que un flujo representativo responde; no sustituye la suite completa.
- **TestClient:** cliente de pruebas que permite enviar peticiones a la aplicación dentro del proceso.

## En una frase

El PR #20 convirtió respuestas que dependían en parte de objetos internos en contratos explícitos y verificables, manteniendo aparte las decisiones de permisos, privacidad y persistencia.
