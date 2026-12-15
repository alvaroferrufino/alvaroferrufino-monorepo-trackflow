# API de TrackFlow: incidencias

Servicio FastAPI que reutiliza `packages/incident_analyzer` para validar, calcular y exportar incidencias sin duplicar la lógica de la CLI. Requiere Python 3.10 o posterior.

## Autenticación (AUTH-01)

La autenticación usa usuarios y perfiles persistidos únicamente en TinyDB (`services/api/data/auth.json`, configurable con `TRACKFLOW_AUTH_DB`) y JWT stateless. Configura `TRACKFLOW_SECRET_KEY` (se acepta también `SECRET_KEY`) con un secreto aleatorio seguro y `ACCESS_TOKEN_EXPIRE_MINUTES` (por defecto 30). No se usa SQL, sesión ni cookie. Nunca guardes la clave secreta en el repositorio.

`POST /users` registra una cuenta con `email`, `password` y campos de perfil opcionales (`name`, `phone`, `address`); siempre asigna el rol `user`. Los roles admitidos son `admin`, `manager` y `user`; el rol elevado debe asignarse de forma controlada directamente por un administrador. Login: `POST /auth/login` con email y contraseña devuelve `access_token`. Envía `Authorization: Bearer <token>` en llamadas protegidas. `GET /auth/me` devuelve email, rol y perfil. `/users` ofrece GET de colección (solo admin), GET/PUT/DELETE por id (propio usuario o admin; email/rol solo admin). `/profiles/me` permite GET/PUT del perfil propio.

Se requiere JWT para las escrituras de proveedores y para analizar/exportar incidencias. El resto de rutas de lectura de proveedores sigue siendo público por compatibilidad en este hito.

Ejemplo de arranque, estableciendo el secreto en el entorno (no en código):

```sh
export TRACKFLOW_SECRET_KEY="$(openssl rand -hex 32)"
export ACCESS_TOKEN_EXPIRE_MINUTES=30
uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

Verificación: ejecutar `uv run pytest services/api/tests`; registrar con `POST /users`, iniciar sesión en `/auth/login` y usar el token como Bearer en una ruta protegida.

Desde la raíz del monorepo, instala/sincroniza dependencias y arranca la API con `uv`:

```sh
uv sync
uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

La documentación interactiva está en `http://127.0.0.1:8000/docs`. CORS admite los orígenes locales `http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:5173` y `http://127.0.0.1:5173`; expone `Content-Disposition` para la descarga desde el navegador.

En GitHub Codespaces también se autoriza el origen del puerto `3000` del Codespace actual, usando `CODESPACE_NAME` y `GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN`. Para otros hosts, define `TRACKFLOW_CORS_ORIGINS` antes de iniciar la API con los orígenes exactos del frontend separados por comas, por ejemplo `TRACKFLOW_CORS_ORIGINS=https://trackflow.example:3000`. El comodín `*` no está permitido. La API y el frontend deben estar accesibles en los puertos `8000` y `3000`, respectivamente; los puertos privados de Codespaces requieren una sesión autorizada.

## Endpoints

`POST /api/incidents/analyze` recibe un archivo con extensión `.csv` en el campo multipart `file`. Su contenido sigue exactamente el [contrato compartido](../../docs/INCIDENTS_SPEC.md), incluido UTF-8 y el orden de cabeceras. Los errores de archivo vacío, extensión incorrecta, codificación o estructura CSV devuelven 400 con `detail`; si falta el campo multipart, FastAPI devuelve 422. Las filas con datos inválidos se contabilizan como errores sin rechazar el archivo completo.

```sh
curl -F 'file=@scripts/incidents-TRACKFLOW.csv' http://127.0.0.1:8000/api/incidents/analyze
```

La respuesta contiene `analysis_id`, `summary` (`total`, `valid`, `invalid`), `errors`, `categories`, `statuses` y `closed_satisfaction_average`. La media es un número JSON o `null` si no hay casos cerrados puntuados. Cada análisis correcto tiene un identificador aleatorio propio; una solicitud inválida no altera los análisis anteriores.

## Directorio de proveedores

La API mantiene el dominio existente de análisis de incidencias e incorpora un directorio CRUD respaldado por TinyDB en disco (`services/api/data/suppliers.json`). La ruta se puede cambiar con `TRACKFLOW_SUPPLIERS_DB`. Las altas validan país/moneda, categorías y tarifa positiva; `updated_at` lo genera el servidor.

Endpoints: `POST /suppliers`, `GET /suppliers` (filtros opcionales `country` y `category`), `GET /suppliers/{id}`, `PATCH /suppliers/{id}/rate`, `PATCH /suppliers/{id}/status` y `DELETE /suppliers/{id}`.

Para cargar los 15 proveedores de `Hito 7/trackflow-BRIEFING-hito-7.md` de forma idempotente, ejecuta `uv run seed`. Solo añade registros ausentes (identidad por nombre y país) y muestra el total añadido; no sobrescribe los existentes.

Instalación desde la raíz: `uv sync`. Pruebas: `uv run pytest services/api/tests`.
`GET /api/incidents/results/export` descarga el análisis indicado en la cabecera `X-Analysis-ID` como `text/csv` con `Content-Disposition: attachment; filename="results.csv"`. Si falta el identificador, es desconocido o su resultado ya no está disponible, devuelve 404 con `detail`. El formato es el mismo que el de la CLI.

Los resultados viven solo en la memoria del proceso: se pierden al reiniciar y no se comparten entre workers o réplicas. Se conservan como máximo 100 análisis; al superar el límite se elimina el más antiguo. Usar un único worker para esta fase; se necesita persistencia compartida antes de escalar. El identificador permite descargar el resultado y debe tratarse como secreto; no sustituye la autenticación. Las cargas se procesan en un directorio temporal que se elimina al terminar; no se conservan los CSV originales.

## Pruebas

```sh
uv run pytest services/api/tests -v
uv run pytest packages/incident_analyzer/tests -v
```

AUTH-01 verified with uv run pytest.

## Telemetry event storage

The migration `migrations/20261215_001_create_telemetry_events.sql` creates `public.telemetry_events` with eight columns: `event_id`, `event_type`, `timestamp`, `service`, `schema_version`, `session_id`, `user_id`, and `tags`. `tags` stores only the event-specific properties allowed by `docs/telemetry/event-schemas.json`; database constraints reject unknown event types, missing required keys, and unapproved property keys. The optional `requestId` is not persisted to keep the table at eight columns.

The migrations use `DATABASE_URL` through the Supabase Transaction Pooler. Apply `20261215_001_create_telemetry_events.sql` and `20261215_002_restrict_telemetry_event_writes.sql` in filename order. The follow-up migration removes direct table access from `service_role` so normal writes pass through API validation, and constrains `service` to `trackflow-api`. `anon` and `authenticated` have no table privileges. The configured `postgres` connection can insert and read but has no `UPDATE`, `DELETE`, or `TRUNCATE` grants; the database owner remains an administrative exception.

`POST /telemetry/events` validates each raw item independently, then inserts all valid items into `telemetry_events` in one bulk statement and reports `received`, `stored`, and `rejected` counts. Backend events published through `publish_event` continue to use `TelemetryOutbox` for forwarding and retries.
