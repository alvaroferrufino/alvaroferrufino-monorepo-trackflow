# Auditoría de serialización de la API — Fases 1, 2 y 3

**Rama:** `feature/serialization-audit`
**Base:** `main` sincronizada con `origin/main` (fetch; `main...origin/main` = `0 0`).
**Ubicación canónica:** `docs/serialization-audit.md` (no hay copia de este informe en otra ruta).
**Alcance:** aplicación `services/api/main.py` y todos los routers montados por ella. Las matrices de Fase 1 conservan el diagnóstico histórico; el estado vigente y la verificación final se registran en «Resultados de Fase 3».

## Verificación inicial del backend (Fase 1)

- Aplicación: `services.api.main:app`, título `TrackFlow API`.
- Intérprete del proyecto: `.venv/bin/python` (Python 3.12); FastAPI 0.165.0 y Uvicorn 0.55.0 importan correctamente.
- Importar `app` y generar OpenAPI funcionó. `app.openapi()` publica **27 paths** y la ruta `/openapi.json` respondió 200; `/docs` y `/redoc` respondieron 200 con `TestClient`. Por tanto, los routers sí se montan correctamente: la propiedad `app.routes` muestra routers incluidos de forma diferida en la versión de FastAPI instalada, así que para inventariar las rutas materializadas se usó OpenAPI, no solo la inspección de esa lista.
- **Alcance exacto de la comprobación Fase 1:** se verificaron la carga/import de `app`, la generación OpenAPI y únicamente las respuestas HTTP de `/openapi.json`, `/docs` y `/redoc` mediante `TestClient` (200). No se invocaron rutas de negocio, no se validaron credenciales ni payloads y no se usaron datos, DB, correo, API externa ni servicios reales. No se levantó un servidor Uvicorn escuchando en un puerto. El lifespan crea tablas SQLModel si hay engine, pero eso no equivale a validar endpoints con persistencia real.
- Rutas utilitarias OpenAPI (`GET/HEAD /openapi.json`, `/docs`, `/docs/oauth2-redirect`, `/redoc`) no son endpoints de dominio y se excluyen de las tablas. OpenAPI publica **27 paths y 39 operaciones HTTP** de dominio (GET/POST/PATCH/PUT/DELETE; excluye HEAD implícito y las rutas de documentación).
- Convenciones de clasificación: **✅ Ya serializado** = hay respuesta explícita `response_model` o un contrato de salida estructurado inequívoco (p. ej. CSV/204); **⚠️ Parcialmente serializado** = respuesta dict/JSON explícita, pero falta un schema de salida que limite y valide campos/relaciones; **❌ Sin serializar** = salida de datos de dominio sin contrato de respuesta y con forma potencialmente cruda/abierta. La marca describe el contrato de serialización, no sustituye una auditoría de autorización.

## 1. Autenticación y cuentas (diagnóstico histórico de Fase 1)

| Método y ruta                | Propósito / acceso                                                | Respuesta actual                                                                          | Estado                      |
| ---------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | --------------------------- |
| `POST /auth/login`           | Credenciales y emisión de token; pública.                         | Dict `{access_token, token_type}` filtrado por `TokenResponse`.                           | ✅ Ya serializado           |
| `POST /auth/forgot-password` | Solicitar reset; pública, mensaje genérico.                       | Dict `{message}` sin `response_model`.                                                    | ⚠️ Parcialmente serializado |
| `POST /auth/reset-password`  | Consumir token y cambiar clave; pública con token de un solo uso. | Dict `{message}` sin `response_model`.                                                    | ⚠️ Parcialmente serializado |
| `POST /auth/change-password` | Cambiar clave; sesión requerida.                                  | Dict `{message}` sin `response_model`.                                                    | ⚠️ Parcialmente serializado |
| `GET /auth/me`               | Perfil de identidad de sesión; autenticado.                       | Dict `{email, role, profile}` validado por `AuthMeResponse`, con `ProfilePublic` anidado. | ✅ Ya serializado           |
| `POST /users`                | Registro público con rol `user`.                                  | Servicio genera usuario público sin hash; `UserPublic` filtra/valida.                     | ✅ Ya serializado           |
| `GET /users`                 | Listado global; solo admin.                                       | Lista de usuarios públicos, `list[UserPublic]`.                                           | ✅ Ya serializado           |
| `GET /users/{user_id}`       | Lectura propia o admin.                                           | Usuario público, `UserPublic`.                                                            | ✅ Ya serializado           |
| `PUT /users/{user_id}`       | Actualización propia o admin; email/rol solo admin.               | Usuario público, `UserPublic`.                                                            | ✅ Ya serializado           |
| `DELETE /users/{user_id}`    | Borrado propio o admin.                                           | `204 No Content`, sin cuerpo.                                                             | ✅ Ya serializado           |
| `GET /profiles/me`           | Leer perfil propio autenticado.                                   | Dict de TinyDB validado por `ProfilePublic`.                                              | ✅ Ya serializado           |
| `PUT /profiles/me`           | Actualizar perfil propio autenticado.                             | Dict de TinyDB validado por `ProfilePublic`.                                              | ✅ Ya serializado           |

### Recomendación para auth

- Los endpoints de contraseñas que responden solo `{message}` tienen forma sencilla, pero carecen de schema documentado y validado. Definir un modelo pequeño, por ejemplo `MessageResponse`, con `message: str`; en forgot mantener siempre el texto indistinguible exista o no la cuenta para evitar enumeración. Reset/change deben devolver únicamente estado/mensaje, nunca token, hash ni contraseña.
- La superficie pública de cuenta ya está razonablemente filtrada por `UserPublic` y por el servicio `_public_user`. Aun así, comprobar con pruebas que `hashed_password`, tokens de reset, secretos de sesión y campos internos nunca aparezcan en registro, login, `/auth/me` ni CRUD. **No se ha observado que estos endpoints los devuelvan actualmente**; el riesgo a controlar es una regresión si se retorna directamente un documento TinyDB/ORM.
- `email` se entrega en registro y `/auth/me` con autenticación no requerida en el primer caso y sí en el segundo. Eso es coherente con el flujo actual, pero debe ser una decisión de producto consciente: minimizar a email/role/perfil necesario; no añadir email a vistas públicas de listas ni datos personales de otros usuarios. Perfil público de usuario hoy excluye contacto y perfil anidado, lo cual es favorable.
- La separación entre usuario y perfil es por IDs (`user_id`), no relación ORM serializada. Mantener respuestas explícitas y no anidar el documento completo de usuario dentro de perfiles.

### Seguridad de identidad: estado observado de `hashed_password` y `email`

- **`hashed_password`:** no hay evidencia en los contratos/salidas examinados de que se devuelva en registro, login, `/auth/me`, CRUD público de usuario o perfiles. `POST /users` transforma el documento mediante `_public_user`; `UserPublic` solo declara `id`, `email`, `is_active`, `role`, `created_at`; login solo entrega token/tipo; `/auth/me` solo email/rol/perfil y `ProfilePublic` tampoco tiene hash. Por tanto, no se afirma una fuga actual. La mejora preventiva es conservar esos allowlists, asegurar que no se devuelvan documentos TinyDB/ORM directamente y añadir pruebas que verifiquen que no aparezcan `hashed_password`, contraseña, token de reset ni secretos.
- **`email` en rutas sin autenticación:** `POST /users` (registro) recibe email y lo devuelve como parte de `UserPublic`; `POST /auth/forgot-password` recibe email pero devuelve un mensaje genérico sin revelar si existe; login recibe email, pero devuelve solo token/tipo o error genérico. Los endpoints anónimos de proveedor/inventario no incluyen email de usuarios en sus DTO, salvo `user_uuid` de movimientos.
- **`email` en rutas autenticadas:** `/auth/me` devuelve el email de la identidad del token; es apropiado para mostrar la cuenta propia. `/users` solo admin devuelve email de cada cuenta; `/users/{user_id}` y `PUT` lo devuelven al propietario o admin, y solo admin puede modificarlo. No ampliar el email a relaciones/listados de records/incidencias/movimientos ni a perfiles de otros usuarios sin autorización explícita y minimización. Los endpoints de perfil self-service no incluyen email.
- La clasificación de serialización no certifica control de acceso: las rutas públicas listadas y el alcance de autorización de datos requieren validación de seguridad independiente.

## 2. Proveedores (diagnóstico histórico de Fase 1)

| Método y ruta                           | Propósito / acceso                                                             | Respuesta actual                                     | Estado            |
| --------------------------------------- | ------------------------------------------------------------------------------ | ---------------------------------------------------- | ----------------- |
| `POST /suppliers`                       | Crear proveedor; autenticado.                                                  | Dict TinyDB (`doc_id`→`id`) validado por `Supplier`. | ✅ Ya serializado |
| `GET /suppliers`                        | Listar con filtros `country`, `category`; actualmente sin dependencia de auth. | Lista de dicts TinyDB, `list[Supplier]`.             | ✅ Ya serializado |
| `GET /suppliers/{supplier_id}`          | Leer por ID; actualmente sin dependencia de auth.                              | Dict TinyDB, `Supplier`.                             | ✅ Ya serializado |
| `PATCH /suppliers/{supplier_id}/rate`   | Actualizar tarifa; autenticado.                                                | Dict TinyDB, `Supplier`.                             | ✅ Ya serializado |
| `PATCH /suppliers/{supplier_id}/status` | Actualizar estado; autenticado.                                                | Dict TinyDB, `Supplier`.                             | ✅ Ya serializado |
| `DELETE /suppliers/{supplier_id}`       | Eliminar; autenticado.                                                         | `204 No Content`.                                    | ✅ Ya serializado |

`Supplier` constituye un contrato tipado, con extras prohibidos y reglas de dominio. No se detecta trabajo obligatorio de serialización para estas respuestas. Pendiente de auditoría de autorización separada: los GET son anónimos por compatibilidad documentada; decidir si datos como email/contacto/cuenta bancaria forman parte del modelo público y aplicar DTO distinto si el directorio debe ser público. No devolver documentos TinyDB completos si en el futuro se añaden campos internos.

## 3. Candidaturas y notas (`/records`; diagnóstico histórico de Fase 1)

Todas las rutas del router requieren usuario autenticado. Los modelos de **entrada** `RecordInput` y `RecordPatch` tienen `extra="allow"`; no son contratos de respuesta y `RecordPatch` admite propiedades arbitrarias.

| Método y ruta                                 | Propósito                                                                          | Respuesta actual                                                                         | Estado                      |
| --------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------- |
| `GET /records`                                | Filtrar por `status`/`stage`, paginar (`page`, `limit`).                           | Dict `{data: lista de documentos clean, total}` sin `response_model`.                    | ❌ Sin serializar           |
| `POST /records`                               | Crear candidatura; 201.                                                            | Dict construido desde `RecordInput` más id/estado/etapa/fecha/notes; sin response model. | ⚠️ Parcialmente serializado |
| `GET /records/{record_id}`                    | Leer una candidatura.                                                              | Documento TinyDB convertido a dict y `clean()`; sin schema.                              | ❌ Sin serializar           |
| `PUT /records/{record_id}`                    | Reemplazar datos conservando estado, etapa, fecha y notas.                         | Dict de entrada/almacenamiento normalizado; sin schema.                                  | ⚠️ Parcialmente serializado |
| `PATCH /records/{record_id}`                  | Actualizar status/stage; combina documento existente con claves extra del payload. | Dict combinado sin schema; extra abierto.                                                | ❌ Sin serializar           |
| `GET /records/{record_id}/notes`              | Listar notas.                                                                      | Lista del campo TinyDB `notes` sin validación de cada elemento.                          | ❌ Sin serializar           |
| `POST /records/{record_id}/notes`             | Añadir nota; 201.                                                                  | Dict `{id, author, content, created_at}` construido con `NoteInput`; sin response model. | ⚠️ Parcialmente serializado |
| `DELETE /records/{record_id}/notes/{note_id}` | Eliminar nota.                                                                     | `204 No Content`.                                                                        | ✅ Ya serializado           |

**Por qué y propuesta:** los documentos completos de records salen de persistencia sin lista permitida de campos. `RecordInput` permite extras y `RecordPatch` acepta arbitrarios; pueden colarse campos internos/futuros (p. ej. anotaciones privadas, evaluación, identificadores de almacenamiento), sobre-extraer PII o alterar la forma entre registros. `clean()` solo normaliza `new` a `received/pending`; no filtra ni valida. Introducir `RecordResponse` con `id`, `full_name`, `email`, `phone`, `position`, `experience_years`, estados/etapas tipados, `created_at` y únicamente relaciones/campos que el cliente necesita. Las notas deben ser un DTO `NoteResponse` (`id`, `author` o identificador de autor según política, `content` autorizado, `created_at`) y listas deben envolver `data`/`total` en `RecordListResponse`. No incluir el registro TinyDB ni claves extra. Revisar además si todos los usuarios autenticados pueden leer toda la PII: serializar no corrige autorización.

## 4. Inventario (`/inventory`; diagnóstico histórico de Fase 1)

| Método y ruta                      | Propósito / acceso                              | Respuesta actual                                                                     | Estado            |
| ---------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------ | ----------------- |
| `GET /inventory/products`          | Listar SKU/stock calculado; sin auth declarada. | Dicts `model_dump()`+`current_stock`, `list[SKUResponse]`.                           | ✅ Ya serializado |
| `POST /inventory/products`         | Crear SKU; autenticado; 201.                    | Dicts derivados de ORM y stock; `SKUResponse`.                                       | ✅ Ya serializado |
| `GET /inventory/products/{sku_id}` | Consultar SKU/stock; sin auth declarada.        | Dict `SKUResponse`.                                                                  | ✅ Ya serializado |
| `POST /inventory/orders/inbound`   | Registrar entrada; autenticado; 201.            | ORM `StockEntry`, extraído por `StockEntryResponse` (`from_attributes=True`).        | ✅ Ya serializado |
| `POST /inventory/orders/outbound`  | Registrar salida; autenticado; 201.             | ORM `StockExit`, extraído por `StockExitResponse` (`from_attributes=True`).          | ✅ Ya serializado |
| `GET /inventory/orders`            | Listar movimientos; sin auth declarada.         | Dicts con SKU y entidad entry/exit; `list[StockMovementResponse]` valida submodelos. | ✅ Ya serializado |

Los modelos de respuesta limitan columnas, pero revisar minimización de `user_uuid` en respuestas de entrada/salida: es identificador del usuario que ejecutó movimiento y se expone actualmente tanto en POST como en `GET /inventory/orders`, que no exige autenticación. Si el consumidor público no lo necesita, excluirlo de `StockEntryResponse`/`StockExitResponse` públicos o proteger el listado; nunca devolver el ORM completo. `StockMovementResponse.sku` es `SKUCreate` y omite `id`/`current_stock`, aunque son datos probablemente útiles en listado; definir un DTO dedicado (p. ej. `SKUInMovementResponse`) con los campos mínimos necesarios y tipar exactamente `entry` o `exit` según `movement_type`. No serializar ambas relaciones completas ni expandir el modelo ORM sin criterio. También revisar si listados anónimos de movimientos son intencionales.

## 5. Incident manager (`/api/incidents`; diagnóstico histórico de Fase 1)

La autenticación del router es obligatoria por defecto; `TRACKFLOW_AUTH_REQUIRED=false|0|no` permite desactivarla para desarrollo local. No habilitar ese modo en producción.

| Método y ruta                               | Propósito                                                                   | Respuesta actual                                                              | Estado                      |
| ------------------------------------------- | --------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | --------------------------- |
| `POST /api/incidents`                       | Crear incidencia; 201, valida payload con `validate_incident` e `Incident`. | `model_dump(mode="json")` produce dict JSON; sin response model.              | ⚠️ Parcialmente serializado |
| `GET /api/incidents/summary`                | Conteos agregados.                                                          | Dict de contadores construido en código; sin response model.                  | ⚠️ Parcialmente serializado |
| `GET /api/incidents`                        | Filtrar por status/origin/branch/category.                                  | Lista directa de documentos TinyDB; anotación `list[dict]`, no limita campos. | ❌ Sin serializar           |
| `GET /api/incidents/{incident_id}`          | Leer incidencia por ID.                                                     | Dict copiado de TinyDB; sin response model.                                   | ❌ Sin serializar           |
| `PATCH /api/incidents/{incident_id}/status` | Transición de estado.                                                       | Dict copiado de documento actualizado; sin response model.                    | ❌ Sin serializar           |

**Por qué y propuesta:** el alta valida los datos y genera ID/fechas del servidor, pero la respuesta no está ligada a un contrato de salida. Las lecturas retornan el documento TinyDB y el patch lo vuelve a exponer completo; campos internos añadidos en persistencia podrían filtrarse y la evolución rompe consumidores. Crear `IncidentResponse` con `id`, `title`, `description`, `branch`, `category`, `status`, `origin`, `created_at`, `updated_at` solo si aplican y se autorizan; serializar las tres rutas de lectura/patch y el alta con ese modelo. Para lista, usar `IncidentListResponse` o lista tipada con paginación definida. `IncidentSummaryResponse` debe fijar contadores y claves/enums. No anidar usuario, auditoría interna ni documentos enteros; si hace falta autor, incluir solo un identificador/pseudónimo autorizado.

## 6. Analizador CSV (`main.py`; diagnóstico histórico de Fase 1)

| Método y ruta                       | Propósito / acceso                                                                  | Respuesta actual                                                                                                                                 | Estado                      |
| ----------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------- |
| `POST /api/incidents/analyze`       | Cargar CSV, computar métricas y guardar resultado en cache; requiere autenticación. | Dict construido manualmente (`analysis_id`, `summary`, `errors`, `categories`, `statuses`, promedio); anotación `-> dict`, sin `response_model`. | ⚠️ Parcialmente serializado |
| `GET /api/incidents/results/export` | Exportar resultado por header `X-Analysis-ID`; requiere autenticación.              | `Response` con bytes CSV, `text/csv` y `Content-Disposition`; no JSON ni modelo.                                                                 | ✅ Ya serializado           |

**Propuesta:** análisis define ya una estructura explícita, pero un `IncidentAnalysisResponse` (con submodelos tipados para resumen, errores, categorías y estados; promedio nullable) estabilizaría OpenAPI y evitaría que un cambio accidental añada campos o cambie tipos. Mantener `analysis_id` como referencia opaca y no devolver filas CSV/personales completas en errores; limitar ejemplos/detalles de error a lo necesario. Export es un formato binario/texto contractual distinto, por lo que `response_model` no aplica: fijar Content-Type, nombre de archivo y no incluir datos fuera del CSV esperado.

## 7. Qué significa cada clasificación y prioridades propuestas en Fase 1

| Clasificación               | Criterio utilizado                                                                                                              |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| ✅ Ya serializado           | Contrato de salida explícito y restrictivo (`response_model`) o respuesta de protocolo sin contenido/CSV con headers definidos. |
| ⚠️ Parcialmente serializado | JSON/dict formado por código o validación de entrada, pero sin modelo de salida que documente y limite campos.                  |
| ❌ Sin serializar           | Documento/lista de persistencia expuesto directamente o payload abierto/combinado sin filtro/validación de respuesta.           |

**Prioridad propuesta para la Fase 2, sujeta a revisión:** (1) records, por PII y `extra="allow"`; (2) lecturas/patch de incidentes por salida TinyDB cruda; (3) movimientos de inventario por `user_uuid` y lectura sin auth; (4) respuestas dict pequeñas de auth y analizador, por contrato/documentación; (5) autorización y minimización de email/contacto en rutas públicas, como trabajo de seguridad complementario. No hay evidencia en esta auditoría de que `/auth/me` o `UserPublic` expongan `hashed_password`; la propuesta es añadir tests de regresión que lo prohíban.

## 8. Revisión histórica por endpoint: necesidad y payload objetivo (Fase 1)

Esta matriz complementa las tablas anteriores: registra para **cada una de las 39 operaciones** si necesita trabajo de serialización y, en caso afirmativo, por qué y cuál sería el contrato de salida. Las recomendaciones son propuestas de Fase 2, no cambios hechos. En endpoints ✅, el payload objetivo es conservar el contrato explícito actual; se anotan riesgos funcionales/privacidad que no cambian su clasificación.

### Auth y usuarios — 12 operaciones

| Método y ruta                | Clasificación               | Por qué / payload de salida recomendado                                                                                                                                                        |
| ---------------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /auth/login`           | ✅ Ya serializado           | No requiere cambio de serialización: conservar `TokenResponse {access_token, token_type}`; jamás agregar email, password, hash o datos del usuario al token response.                          |
| `POST /auth/forgot-password` | ⚠️ Parcialmente serializado | Falta schema. Usar `MessageResponse {message}` genérico e idéntico exista o no la cuenta; no retornar email, token de reset ni indicar existencia.                                             |
| `POST /auth/reset-password`  | ⚠️ Parcialmente serializado | Falta schema. Usar solo `MessageResponse`; nunca reflejar contraseña, hash/token consumido ni usuario completo.                                                                                |
| `POST /auth/change-password` | ⚠️ Parcialmente serializado | Falta schema. Usar solo `MessageResponse`; no devolver credenciales ni entidad de usuario.                                                                                                     |
| `GET /auth/me`               | ✅ Ya serializado           | Conservar `AuthMeResponse {email, role, profile: ProfilePublic}` del usuario autenticado; no expandir a credenciales ni perfiles de terceros.                                                  |
| `POST /users`                | ✅ Ya serializado           | Conservar `UserPublic {id,email,is_active,role,created_at}`; aunque la ruta es pública y devuelve el email de la cuenta recién creada, no incluir hash/password/token ni perfil privado extra. |
| `GET /users`                 | ✅ Ya serializado           | Conservar `list[UserPublic]`, solo admin. Email es PII: mantener protección admin y no ampliar los campos del DTO sin necesidad.                                                               |
| `GET /users/{user_id}`       | ✅ Ya serializado           | Conservar `UserPublic` solo propio/admin; no serializar documento TinyDB completo ni credenciales.                                                                                             |
| `PUT /users/{user_id}`       | ✅ Ya serializado           | Conservar `UserPublic` solo propio/admin (email/rol editables solo admin); no devolver el valor de password ni hash.                                                                           |
| `DELETE /users/{user_id}`    | ✅ Ya serializado           | Mantener `204` vacío; no retornar el usuario borrado ni email.                                                                                                                                 |
| `GET /profiles/me`           | ✅ Ya serializado           | Conservar `ProfilePublic {id,user_id,name,phone,address}` propio; no anidar usuario/email/hash y mantener acceso self-service.                                                                 |
| `PUT /profiles/me`           | ✅ Ya serializado           | Igual `ProfilePublic`; limitar salida a perfil propio, sin incluir datos de auth.                                                                                                              |

### Proveedores — 6 operaciones

| Método y ruta                           | Clasificación     | Por qué / payload de salida recomendado                                                                                                                    |
| --------------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /suppliers`                       | ✅ Ya serializado | Conservar `Supplier` tipado y filtrado; comprobar si su schema incluye datos comerciales que no deban publicarse, pero no retornar documento TinyDB crudo. |
| `GET /suppliers`                        | ✅ Ya serializado | Conservar `list[Supplier]`; la ruta actualmente anónima exige decisión de acceso y de campos públicos, no ampliar a campos internos.                       |
| `GET /suppliers/{supplier_id}`          | ✅ Ya serializado | Conservar `Supplier`; igual que la colección, revisar acceso anónimo y datos comerciales sensibles.                                                        |
| `PATCH /suppliers/{supplier_id}/rate`   | ✅ Ya serializado | Conservar `Supplier` tras actualización; no retornar auditoría interna/objeto de persistencia.                                                             |
| `PATCH /suppliers/{supplier_id}/status` | ✅ Ya serializado | Conservar `Supplier`; mantener enumeración/valores validados y sin relaciones no necesarias.                                                               |
| `DELETE /suppliers/{supplier_id}`       | ✅ Ya serializado | Mantener `204` sin cuerpo.                                                                                                                                 |

### Records y notas — 8 operaciones

| Método y ruta                                 | Clasificación               | Por qué / payload de salida recomendado                                                                                                                              |
| --------------------------------------------- | --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /records`                                | ❌ Sin serializar           | Puede revelar campos extra/PII de TinyDB; usar `RecordListResponse {data: list[RecordResponse], total, page, limit}` y allowlist explícita.                          |
| `POST /records`                               | ⚠️ Parcialmente serializado | Dict construido sin schema y entrada `extra=allow`; responder `RecordResponse` solo con campos de negocio permitidos e ID/fechas generados por servidor.             |
| `GET /records/{record_id}`                    | ❌ Sin serializar           | Documento completo `clean()` no filtra claves; devolver el mismo `RecordResponse` que POST/lista, sin campos internos.                                               |
| `PUT /records/{record_id}`                    | ⚠️ Parcialmente serializado | Dict basado en entrada y almacenamiento; devolver `RecordResponse` estable, no reflejar extras que alteren contrato.                                                 |
| `PATCH /records/{record_id}`                  | ❌ Sin serializar           | Mezcla claves extra arbitrarias con el documento persistido; limitar request a status/stage y salida a `RecordResponse` allowlisted.                                 |
| `GET /records/{record_id}/notes`              | ❌ Sin serializar           | Lista persistida sin validar; devolver `list[NoteResponse]` tipada, sin campos arbitrarios ni autor/relaciones privadas.                                             |
| `POST /records/{record_id}/notes`             | ⚠️ Parcialmente serializado | Dict tiene forma conocida pero carece contrato; responder `NoteResponse {id,author,content,created_at}`, con autor identificable solo conforme a política de acceso. |
| `DELETE /records/{record_id}/notes/{note_id}` | ✅ Ya serializado           | Mantener `204`; no retornar contenido borrado.                                                                                                                       |

### Inventario — 6 operaciones

| Método y ruta                      | Clasificación     | Por qué / payload de salida recomendado                                                                                                                                         |
| ---------------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /inventory/products`          | ✅ Ya serializado | Conservar `list[SKUResponse]`; como lectura anónima, limitarlo a campos de catálogo/stock aprobados, sin datos de usuario.                                                      |
| `POST /inventory/products`         | ✅ Ya serializado | Conservar `SKUResponse`; no retornar ORM ni relaciones no incluidas en el contrato.                                                                                             |
| `GET /inventory/products/{sku_id}` | ✅ Ya serializado | Conservar `SKUResponse`; la ruta anónima no debe revelar metadatos internos.                                                                                                    |
| `POST /inventory/orders/inbound`   | ✅ Ya serializado | Conservar `StockEntryResponse`; evaluar retirar `user_uuid` de la respuesta pública de creación si cliente no lo necesita; no incluir relación ORM completa.                    |
| `POST /inventory/orders/outbound`  | ✅ Ya serializado | Conservar `StockExitResponse`; misma minimización de `user_uuid`; no incluir usuario completo.                                                                                  |
| `GET /inventory/orders`            | ✅ Ya serializado | Conservar lista tipada, pero revisar que `user_uuid` no quede expuesto en ruta anónima. Usar SKU anidado mínimo y una sola relación entry/exit por movimiento; no expandir ORM. |

### Incidencias manager y analizador CSV — 7 operaciones

| Método y ruta                               | Clasificación               | Por qué / payload de salida recomendado                                                                                                                                                                          |
| ------------------------------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /api/incidents`                       | ⚠️ Parcialmente serializado | Validación de entrada no fija salida OpenAPI; usar `IncidentResponse` allowlisted con id/título/descripción/categoría/estado/origen/sucursal/fechas autorizadas. No añadir actor ni campos internos por defecto. |
| `GET /api/incidents/summary`                | ⚠️ Parcialmente serializado | Dict sin schema; usar `IncidentSummaryResponse` con total y mapas de contadores tipados/enumerados, sin documentos o datos personales.                                                                           |
| `GET /api/incidents`                        | ❌ Sin serializar           | Retorna documentos TinyDB; fijar `list[IncidentResponse]` o envelope paginado, filtrado a campos de negocio aprobados.                                                                                           |
| `GET /api/incidents/{incident_id}`          | ❌ Sin serializar           | Copia del documento completo; usar `IncidentResponse`, sin metadatos internos ni relaciones innecesarias.                                                                                                        |
| `PATCH /api/incidents/{incident_id}/status` | ❌ Sin serializar           | Devuelve documento completo actualizado; limitar salida a `IncidentResponse` y no incluir campos internos/auditoría no autorizada.                                                                               |
| `POST /api/incidents/analyze`               | ⚠️ Parcialmente serializado | Dict manual estable hoy, pero sin schema; usar `IncidentAnalysisResponse` con summary/errores/categorías/estados tipados y promedio nullable, sin filas crudas del CSV ni datos personales innecesarios.         |
| `GET /api/incidents/results/export`         | ✅ Ya serializado           | Mantener respuesta CSV con `text/csv` y `Content-Disposition`; no aplica response_model JSON. Limitar contenido a columnas del contrato de exportación y conservar protección autenticada.                       |

**Conteo de control de Fase 1:** 12 auth/usuarios + 6 proveedores + 8 records/notas + 6 inventario + 7 incidencias/análisis = **39 operaciones** en **27 paths** de dominio. La matriz anterior describe el estado inspeccionado antes de implementar Fase 2.

## Fase 2 implementada: contratos de salida objetivo

Los siguientes contratos son los campos allowlisted de salida tras la implementación de Fase 2. Las relaciones se mantienen explícitas: perfiles no anidan usuario; notas solo aparecen dentro de `RecordResponse` como lista de `NoteResponse`; incidentes no anidan usuario ni auditoría; los movimientos incluyen una proyección mínima del SKU y exactamente una relación `entry` o `exit`. Las respuestas de entrada/salida de inventario pueden incluir `user_uuid` opcional cuando está disponible; este campo se conserva deliberadamente por compatibilidad. Los endpoints 204 y la exportación CSV son excepciones de protocolo: no tienen cuerpo JSON y declaran `response_model=None`.

| Operación/es modificada/s                                                                                                    | Payload de salida objetivo                                                                                                                    | Relaciones / exclusiones                                                                                                              |
| ---------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/change-password`                                      | `MessageResponse {message: str}`                                                                                                              | Sin email, contraseña, hash, token ni usuario. Forgot mantiene mensaje genérico.                                                      |
| `POST /users`                                                                                                                | `UserRegistered {id, is_active, role, created_at}`                                                                                            | Omite email; sin perfil ni secretos.                                                                                                  |
| `GET /records`                                                                                                               | `RecordListResponse {data: list[RecordResponse], total}`; cada elemento incluye campos declarados de candidatura, estado/etapa, fecha y notas | No expone claves TinyDB/extra; notas anidadas como `NoteResponse`; ficheros restringidos a `name,type,size,content_base64`.           |
| `POST /records`                                                                                                              | `RecordResponse`                                                                                                                              | `RecordCreateInput` permite campos declarados y compatibilidad heredada `status`/`stage`, normalizados; sin extras.                   |
| `GET /records/{record_id}`, `PUT /records/{record_id}`, `PATCH /records/{record_id}`                                         | `RecordResponse`                                                                                                                              | PUT acepta campos de candidatura; PATCH solo `status`/`stage`. Notas son la única relación anidada.                                   |
| `GET /records/{record_id}/notes`, `POST /records/{record_id}/notes`                                                          | `list[NoteResponse]` / `NoteResponse {id, author, content, created_at}`                                                                       | Proyección plana de nota; no se anida autor ni entidad completa.                                                                      |
| `POST /api/incidents`, `GET /api/incidents`, `GET /api/incidents/{incident_id}`, `PATCH /api/incidents/{incident_id}/status` | `IncidentResponse {id,title,description,category,status,origin,branch,created_at,updated_at}`                                                 | Sin usuario/FK/auditoría ni otros campos TinyDB. Requests Pydantic conservan validación histórica 400 para requeridos/campos extra.   |
| `GET /api/incidents/summary`                                                                                                 | `IncidentSummaryResponse {total,status,category,origin,branch}`                                                                               | Solo mapas de contadores; sin documentos ni relaciones.                                                                               |
| `POST /api/incidents/analyze`                                                                                                | `IncidentAnalysisResponse {analysis_id,summary,errors,categories,statuses,closed_satisfaction_average}`                                       | Submodelo de resumen; no filas CSV ni datos personales.                                                                               |
| `POST /inventory/orders/inbound`, `POST /inventory/orders/outbound`, `GET /inventory/orders`                                 | Responses tipados de movimiento; el listado incluye `SKUInMovementResponse {id,name,sku,category,warehouse,current_stock}`                    | `user_uuid` es opcional en respuestas entry/exit; SKU es proyección plana y el movimiento valida exactamente una relación entry/exit. |
| `DELETE /users/{user_id}`, `DELETE /suppliers/{supplier_id}`, `DELETE /records/{record_id}/notes/{note_id}`                  | `response_model=None`; HTTP 204 sin cuerpo                                                                                                    | Excepción de protocolo: no existe payload JSON que serializar.                                                                        |
| `GET /api/incidents/results/export`                                                                                          | `response_model=None`; CSV contractual                                                                                                        | Excepción de protocolo: `text/csv` y `Content-Disposition`, sin modelo JSON.                                                          |

Los demás endpoints conservan sus response models existentes y sus payloads allowlisted. En auth, `GET /auth/me` es la única respuesta de identidad cuyo contrato mantiene explícitamente el email de la propia cuenta autenticada; el registro público no lo devuelve. `hashed_password`, contraseñas y tokens internos quedan excluidos de todos los modelos de salida.

Cada operación de las 39 auditadas declara explícitamente `response_model`; las excepciones sin JSON lo fijan a `None` (tres 204 y una exportación CSV). OpenAPI se verificó con 39 operaciones documentadas. Fase 2 ajusta contratos y filtros de serialización, sin cambiar la arquitectura de persistencia ni implementar nuevas relaciones ORM.

## Fuentes de código inspeccionadas

- `services/api/main.py`
- `services/api/routes/auth.py`, `users.py`, `profiles.py`, `records.py`, `suppliers.py`, `inventory.py`, `incidents.py`
- `services/api/auth.py`, `auth_models.py`, `auth_service.py`, `password_reset_service.py`
- `services/api/models.py`, `inventory_models.py`, `inventory_schemas.py`, `incident_models.py`
- `services/api/records_database.py`, `incidents_database.py`, `inventory_service.py`

> Las matrices iniciales conservan el diagnóstico del estado de Fase 1; el apartado de Fase 2 registra los contratos implementados. El inventario y las comprobaciones actuales de Fase 3 prevalecen ante cualquier diferencia histórica.

## Resultados de Fase 3 — verificación final

**Rama:** `feature/serialization-audit`. **Informe canónico:** `docs/serialization-audit.md`; la búsqueda de archivos con el nombre `serialization-audit` encontró únicamente esta ruta.

### Estado actual de las 39 operaciones

Tras revisar los response models de Fase 2 y ejecutar las comprobaciones descritas a continuación, las 39 operaciones HTTP de dominio quedan verificadas como **✅ contrato de respuesta definido**. Esta marca significa que la respuesta cumple su modelo de salida o su contrato de protocolo; no certifica autorización, privacidad ni ausencia de bugs funcionales. Para dejar una sola matriz corta y legible, las rutas se agrupan por área:

| Área                          | Operaciones verificadas ✅                                                                                                                                                                                                                                                   |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Auth, cuentas y perfiles (12) | `POST /auth/login`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/change-password`, `GET /auth/me`, `POST /users`, `GET /users`, `GET /users/{user_id}`, `PUT /users/{user_id}`, `DELETE /users/{user_id}`, `GET /profiles/me`, `PUT /profiles/me`. |
| Proveedores (6)               | `POST /suppliers`, `GET /suppliers`, `GET /suppliers/{supplier_id}`, `PATCH /suppliers/{supplier_id}/rate`, `PATCH /suppliers/{supplier_id}/status`, `DELETE /suppliers/{supplier_id}`.                                                                                      |
| Records y notas (8)           | `GET /records`, `POST /records`, `GET /records/{record_id}`, `PUT /records/{record_id}`, `PATCH /records/{record_id}`, `GET /records/{record_id}/notes`, `POST /records/{record_id}/notes`, `DELETE /records/{record_id}/notes/{note_id}`.                                   |
| Inventario (6)                | `GET /inventory/products`, `POST /inventory/products`, `GET /inventory/products/{sku_id}`, `POST /inventory/orders/inbound`, `POST /inventory/orders/outbound`, `GET /inventory/orders`.                                                                                     |
| Incidentes y análisis (7)     | `POST /api/incidents`, `GET /api/incidents/summary`, `GET /api/incidents`, `GET /api/incidents/{incident_id}`, `PATCH /api/incidents/{incident_id}/status`, `POST /api/incidents/analyze`, `GET /api/incidents/results/export`.                                              |

**Excepciones explícitas:** `DELETE /users/{user_id}`, `DELETE /suppliers/{supplier_id}` y `DELETE /records/{record_id}/notes/{note_id}` devuelven HTTP 204 sin contenido y tienen `response_model=None`. La exportación CSV usa `response_model=None` porque su cuerpo no es JSON: su contrato es CSV con tipo de contenido y encabezados de descarga. No se considera que estas cuatro rutas carezcan de contrato: el contrato es de protocolo, no un schema JSON.

### Pruebas ejecutadas

- Suite existente: `/workspaces/alvaroferrufino-monorepo-trackflow/.venv/bin/python -m pytest services/api/tests` → **60 passed in 25.50s**.
- Smoke tests HTTP con `TestClient` contra `services.api.main:app`, bases temporales y sin servicios externos:
  - `POST /users` con email/password de prueba → HTTP 201; claves exactamente `id`, `is_active`, `role`, `created_at`. Se confirmó que no devuelve email ni secretos.
  - `POST /auth/forgot-password` para una cuenta inexistente → HTTP 200; clave exactamente `message` (respuesta genérica).
  - `GET /inventory/products` → HTTP 200 y cuerpo JSON tipo lista (vacía en la base temporal sin catálogo sembrado).
- OpenAPI: el backend publica 27 paths y 39 operaciones de dominio; las rutas utilitarias de documentación se excluyen del conteo. Los tres endpoints smoke se contrastaron con las formas/modelos de salida definidos.
- La app se probó en proceso mediante `TestClient`; no se dejó servidor escuchando en un puerto. No se hicieron llamadas a correo, API externas ni bases compartidas.

### Observaciones que siguen fuera del alcance

La marca ✅ solo verifica serialización. La autorización de listados anónimos, revisión de exposición/minimización de `user_uuid` y datos comerciales, y otras decisiones de seguridad siguen requiriendo auditoría propia. Los contratos de respuesta de usuarios no incluyen `hashed_password`; `POST /users` omite email, pero `/auth/me` devuelve el email propio autenticado y `UserPublic` puede devolver email en las rutas protegidas correspondientes. En inventario, `user_uuid` puede aparecer como campo opcional de movimientos: no afirmar que esté excluido.
