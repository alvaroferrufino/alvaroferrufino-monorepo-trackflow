# Plan de pruebas — AUTH-088, API-042 y FE-019

> **Estado:** aprobado. Se confirma la inclusión de perfiles en AUTH-088, incidencias como tercer grupo API-042, Jest para pruebas unitarias FE-019 además de Playwright y el caso de cambio de contraseña a la misma contraseña según el comportamiento actual.

## Objetivo y alcance

Validar que las personas de TrackFlow pueden autenticarse y recuperar el acceso con seguridad, que los equipos operativos mantienen registros coherentes y que el frontend del Talent Pipeline Tracker aplica de forma consistente sesión, detección de duplicados y teléfonos internacionales. Los casos se centran en resultados y reglas de negocio, no en detalles internos de FastAPI, Next.js o el formato de transporte.

## Dependencias de testing

Se añadieron `pytest-cov` y se confirmó `pytest` en el grupo dev; `httpx` continúa declarado para el cliente de pruebas de FastAPI. Se instalaron `jest`, `@types/jest` y `ts-jest` en `uis/talent-pipeline-tracker/`, donde también se mantiene Playwright para E2E. Configuración Jest: `uis/talent-pipeline-tracker/jest.config.ts`.

Comandos de instalación ejecutados:

```bash
# Desde la raíz del monorepo; conserva pytest/httpx si ya están declarados.
uv add --dev pytest pytest-cov httpx

# Desde uis/talent-pipeline-tracker/
npm install --save-dev jest @types/jest ts-jest jest-environment-jsdom
```

Nota de compatibilidad: desde la raíz, npm encontró otra configuración y falló por el conflicto entre TypeScript 7 y `ts-jest` 29 (que requiere TypeScript <7); la instalación correcta se ejecutó dentro de `uis/talent-pipeline-tracker/`, donde TypeScript instalado es 5.9.3. Jest 30 requiere instalar `jest-environment-jsdom` de forma explícita. npm reportó 25 avisos de auditoría (24 moderados, 1 crítico), pendientes de revisión por separado.

## AUTH-088 — autenticación y perfiles

Implementación inspeccionada: `services/api/routes/auth.py`, `auth_service.py`, `password_reset_service.py`, `auth_models.py` y `routes/profiles.py`. Las rutas de autenticación son `/auth/login`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`, `/auth/me`; el autoservicio de perfil está en `/profiles/me`.

### `POST /auth/login`

- **Camino feliz:** cuenta activa con email/contraseña válidos; autentica y permite usar el token para consultar la identidad. Comprueba que el empleado legítimo recupera acceso operativo.
- **Límites:** email válido con espacios/mayúsculas según normalización del servicio; contraseña vacía; cuenta inactiva. Comprueba que diferencias de escritura no crean bloqueos y que cuentas dadas de baja no acceden.
- **Hallazgo para corregir o decidir:** `auth_service.get_user_by_email()` solo aplica `.lower()` y no elimina espacios, aunque recuperación sí usa `.strip().lower()`. Por tanto, espacios accidentales pueden impedir login; definir normalización única y añadir caso tras decidir si se recortan espacios.
- **Fallos:** email inexistente o contraseña incorrecta; ambos deben fallar sin revelar cuál dato fue incorrecto. Protege la confidencialidad de la plantilla y dificulta la enumeración de cuentas.

### `POST /auth/forgot-password`

- **Camino feliz:** cuenta activa solicita recuperación; se genera un token de un solo uso, se invalida el token activo anterior y se registra el resultado de envío. Evita que un enlace antiguo reabra el acceso.
- **Límites:** dirección desconocida o cuenta inactiva; repetir solicitudes hasta el límite por email; solicitud posterior al límite. La respuesta pública debe mantener el mismo mensaje sin confirmar si la cuenta existe, y el límite debe contener abuso sin afectar a toda la plantilla.
- **Fallos:** fallo de configuración/proveedor de correo. La operación no debe filtrar detalles internos ni confirmar públicamente el estado de la cuenta; debe quedar un resultado auditable.

### `POST /auth/reset-password`

- **Camino feliz:** token activo y vigente más contraseña nueva válida; cambia la contraseña y marca el token como usado. Confirma que la recuperación restablece acceso una sola vez.
- **Límites:** contraseña por debajo de 8 caracteres o por encima del máximo de entrada; token vacío o demasiado largo; reutilizar token usado o sustituido por una solicitud más reciente. Evita credenciales débiles y enlaces reutilizables.
- **Fallos:** token aleatorio, malformado, expirado, invalidado, usuario inexistente/inactivo o registro de expiración corrupto. Debe rechazarse sin cambiar credenciales; no se debe permitir acceso con enlaces caducados.
- **Hallazgo adicional:** `int(record["user_id"])` puede lanzar `ValueError`/`TypeError` ante un registro corrupto y acabar en 500 en vez del rechazo genérico; contemplar test de corrupción y normalizarlo como token inválido.

### `POST /auth/change-password`

- **Camino feliz:** sesión válida, contraseña actual correcta y nueva de al menos 8 caracteres; la nueva credencial funciona y la anterior deja de hacerlo.
- **Límites:** campos vacíos, nueva contraseña demasiado corta/larga y nueva contraseña igual a la actual. El servicio actual permite el mismo valor si la contraseña actual verifica y registra el cambio como `success`; se probará y documentará ese comportamiento observable. Como mejora futura, producto puede decidir si exigir una contraseña distinta.
- **Fallos:** contraseña actual incorrecta o ausencia/token inválido. No debe mutarse la cuenta si falla la verificación y el usuario debe conservar una vía clara para reintentar.

### `GET /auth/me`

- **Camino feliz:** token válido devuelve email, rol y perfil asociado. Confirma que el contexto de sesión representa a la persona y permisos correctos.
- **Límites:** perfil inexistente para una cuenta válida; aclarar el comportamiento esperado de recuperación/consistencia, pues el servicio actualmente devuelve perfil no encontrado.
- **Fallos:** token ausente, inválido, manipulado o expirado; no debe exponerse identidad ni permitir continuar una sesión caducada.

### `GET /profiles/me` y `PUT /profiles/me`

- **Camino feliz:** usuario autenticado consulta y actualiza nombre, teléfono y dirección; confirmar que al volver a consultar se mantienen los cambios de su propio perfil.
- **Límites:** actualización vacía y valores opcionales vacíos/nulos. Debe definirse si se aceptan para borrar datos o se ignoran, evitando borrar datos de contacto por un formulario incompleto.
- **Hallazgo adicional:** los campos aceptan `null` y `""`; `PUT` con `phone: null` borra el contacto, pero no existe política explícita de validación/formato de teléfono o dirección. Mantener el caso de limpieza intencional y decidir reglas de negocio antes de endurecer validación.
- **Fallos:** sesión ausente/inválida y perfil asociado inexistente; el usuario no puede modificar el perfil de otra persona mediante estas rutas de autoservicio.

## API-042 — grupos de endpoints del backoffice no relacionados con auth

### Registros de candidaturas y notas — `services/api/routes/records.py`

- Crear candidatura válida, listar con paginación y filtrar por estado/etapa: el equipo de Personas debe recuperar el pipeline correcto sin perder candidaturas al cambiar de página.
- Crear con nombre/email/teléfono/puesto vacíos o experiencia fuera de 0–50: impedir fichas que no permiten tomar decisiones de selección.
- Actualizar una candidatura: `PUT` conserva estado, etapa, fecha y notas; `PATCH` cambia estado/etapa y rechaza una modificación sin campos admitidos. Preserva el historial de selección durante cambios de datos personales.
- Notas: añadir/listar/eliminar nota; rechazar autor/contenido vacío, límites excedidos, candidatura inexistente y nota inexistente. Mantiene trazabilidad útil para decisiones entre reclutadores.
- Aislamiento: acceso sin sesión rechaza operaciones del pipeline; los datos de candidaturas no deben quedar disponibles a usuarios anónimos.

### Directorio de proveedores/transportistas — `services/api/routes/suppliers.py`

- Alta autenticada y consulta/listado filtrado por país/categoría: el equipo de tráfico puede localizar proveedores pertinentes a la operación de Los Ángeles o Zaragoza.
- Cambiar tarifa y estado con rol autenticado, y comprobar persistencia; la tarifa debe reflejar el coste operativo vigente y el estado si el proveedor puede asignarse.
- Límites: categorías/país sin coincidencias; tarifa o estado fuera de los valores admitidos por los modelos. Evita mostrar candidatos no aplicables o condiciones incoherentes.
- Fallos: modificar/eliminar proveedor inexistente y escrituras sin autenticación. No se debe crear una tarifa o activar/desactivar un proveedor por error ni permitir cambios anónimos.
- El listado y lectura son públicos en la implementación actual: anotar como comportamiento a validar/revisar con producto por si el directorio debe ser solo interno.

### Incidencias operativas — `services/api/routes/incidents.py`

- Crear incidencia válida que comienza abierta; listar y filtrar por estado, origen, sucursal y categoría; consultar resumen. Permite a coordinadores de almacén/última milla priorizar fallos por sede y causa.
- Límites: título/descripción/valores de catálogo vacíos o inválidos; intentar crear incidencia en estado distinto de abierto; campo no soportado. Mantiene clasificación comparable y evita saltarse el flujo de triage.
- Estado: transición permitida actualiza la incidencia; transición prohibida, estado ausente y entidad inexistente se rechazan. Evita cerrar o reabrir incidencias fuera de la secuencia de resolución.
- Acceso: sin token falla por defecto; modo local sin auth solo cuando está explícitamente configurado. Evita exposición de incidencias internas en el backoffice.

## FE-019 — helpers TypeScript del Talent Pipeline Tracker

### `apiUrl` — `app/lib/auth.ts`

- Paths con y sin `/` inicial producen una URL `/api/...` consistente para que login, perfil y pipeline usen el proxy same-origin.
- Path raíz y prefijos ya presentes: detectar separadores dobles o prefijos duplicados como límites de configuración para no dirigir solicitudes a una ruta diferente.

### `protectedApiFetch` — `app/lib/auth.ts`

- Con token guardado adjunta Bearer y conserva cabeceras/opciones del llamador; sin token hace la petición sin fabricar credenciales. Mantiene la sesión legítima y permite distinguir estados anónimos.
- Respuesta no-401 conserva sesión; respuesta 401 borra token y redirige a login excepto si ya está en `/login`. Evita que el usuario siga operando con sesión caducada y evita redirecciones repetidas.
- Errores de red no deben confundirse con 401 ni borrar el token automáticamente: una caída temporal de API no debe cerrar una sesión válida.

### `hasDuplicateEmail` — `app/lib/candidate-duplicates.ts`

- Email existente con diferencias de mayúsculas/espacios se detecta; email nuevo devuelve no duplicado. Evita dos fichas para la misma candidatura.
- Al editar, excluir el ID propio no marca su email actual como duplicado; sí detectar otra ficha coincidente.
- Duplicado situado en página posterior se encuentra; paginación vacía antes de alcanzar `total`, respuesta incoherente, ficha incompleta y error de API deben fallar de forma explícita, no concluir falsamente que el email está libre.

### `internationalPhone` y `getPhoneFields` — `app/lib/phones.ts`

- Convertir un número nacional válido a E.164 para el país seleccionado; recuperar país y número nacional al editar un teléfono almacenado.
- Probar números imposibles, caracteres no admitidos, número vacío y código de país incompatible; no aceptar un teléfono inválido como contacto de candidatura.
- Casos multinacionales con prefijos compartidos (por ejemplo, región +1) deben conservar el país preferido cuando el código coincide; un prefijo no identifica por sí solo el país y una clasificación errónea dificulta contactar candidaturas de EE. UU. y España.

## Cómo ejecutar cada suite

- **Toda la suite Python (API y módulos de backoffice):** desde la raíz, `uv run pytest services/api/tests`. Incluye `services/api/tests/test_auth.py`, `services/api/tests/test_password_reset_endpoints.py`, `services/api/tests/test_records.py`, `services/api/tests/test_suppliers.py`, `services/api/tests/test_incidents.py` y `services/api/tests/test_incident_manager_api.py`.
- **Cobertura Python:** desde la raíz, `uv run pytest --cov=services.api --cov-report=term-missing services/api/tests`. El objetivo de AUTH-088 es superar el 70% de cobertura en los módulos de autenticación; la cobertura global puede diferir del umbral específico.
- **Unit tests TypeScript:** desde `uis/talent-pipeline-tracker/`, `npm exec jest -- --coverage`.
- **E2E del frontend:** desde `uis/talent-pipeline-tracker/`, `npm run test:e2e`.

Las suites FE-019 están en `uis/talent-pipeline-tracker/__tests__/auth.test.ts`, `candidate-duplicates.test.ts` y `phones.test.ts`. Cubren `apiUrl`, `protectedApiFetch`, `hasDuplicateEmail`, `internationalPhone` y `getPhoneFields`, con caminos felices, errores de API/red y entradas incoherentes o inválidas.

## Flujo asistido por IA y hallazgos

La revisión asistida identificó discrepancia de normalización de email entre login y recuperación, errores no normalizados con registros corruptos de reset y ausencia de política explícita para limpiar datos opcionales del perfil. El comportamiento de contraseña idéntica está confirmado por test y documentado como aceptación actual; se deja como decisión de producto futura. En el resumen de incidencias, el test inicial esperaba una segunda alta con la categoría `late_delivery`, que no existe en el catálogo; la ruta la rechazaba y por eso el total permanecía en uno. Se usó `delivery_failure` (categoría válida), se comprobó explícitamente que la creación devuelve 201 y se confirmó el total y las agrupaciones. El fixture asigna un TinyDB temporal por test para aislar el estado. En FE-019 también se cubrieron error de red sin borrar token, payload de pipeline malformado, email libre, y número telefónico incompatible con el país. No se cambió lógica de producción dentro de esta tarea de tests.

## Resultados de cobertura

Resultados ejecutados el 2026-12-05:

- Python: `uv run pytest --cov=services.api --cov-report=term-missing services/api/tests` — **53 passed, 0 failed**, cobertura global 92%. Módulos API-042: `services/api/routes/records.py` 99%, `suppliers.py` 100%, `incidents.py` 95%; todos superan el mínimo del 60%. `auth.py` 88%, `auth_service.py` 92%, `password_reset_service.py` 74%, `routes/auth.py` 100% y `routes/profiles.py` 100%. Se mostró una advertencia de deprecación de Starlette/httpx, sin fallos.
- Jest: desde `uis/talent-pipeline-tracker/`, `npm exec jest -- --coverage` — **3 suites y 13 tests pasan, 0 fallos**. Cobertura total de helpers: statements 83.95%, branches 83.5%, functions 78.57%, lines 88.57%. Por archivo: `auth.ts` 69.44% statements, `candidate-duplicates.ts` 92.59%, `phones.ts` 100%.

La invocación de `uv run pytest` sin ruta recolectó cero tests, por lo que se mantiene la ruta explícita. Jest debe ejecutarse en el directorio del paquete frontend para resolver las dependencias locales; desde la raíz npm intenta solicitarlas.
