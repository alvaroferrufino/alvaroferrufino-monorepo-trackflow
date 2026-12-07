# Aprendizaje: contratos de serialización en TrackFlow

## Resumen ejecutivo

Esta tarea hizo que la API de TrackFlow describa y controle mejor qué datos devuelve cada ruta. Antes, algunas rutas respondían con diccionarios construidos a mano o documentos completos de la base de datos. Eso podía hacer que un campo interno apareciera por accidente o que dos respuestas equivalentes tuvieran formas distintas.

La solución no reemplazó la arquitectura: se añadieron modelos Pydantic de respuesta y se asociaron a los endpoints existentes. La suite de API terminó con **60 pruebas correctas**, y tres rutas se probaron por HTTP en una aplicación aislada. No se modificaron datos reales ni se levantó un servidor público.

## 1. El problema explicado desde cero

Una API es una interfaz que permite que una aplicación solicite información a otra. Por ejemplo, la interfaz web puede pedir `GET /inventory/products` y recibir una lista en JSON.

La base de datos guarda datos para el funcionamiento interno. El cliente de la API no debería recibir automáticamente todo lo que haya guardado. Puede haber campos privados, técnicos o que aún no forman parte del contrato público.

**Serializar** es convertir datos de Python —por ejemplo, un objeto o diccionario— a un formato que pueda enviarse por HTTP, normalmente JSON. Si una ruta devuelve directamente un documento de TinyDB o un objeto ORM, es más fácil que el formato cambie o filtre campos nuevos sin querer.

## 2. Las piezas principales

### FastAPI y los endpoints

FastAPI recibe la petición, ejecuta la función de la ruta y convierte su resultado a una respuesta HTTP. Por ejemplo, `POST /users` crea una cuenta y devuelve el estado HTTP 201 junto con un JSON.

### Pydantic y los modelos

Pydantic define modelos con campos y tipos. Por ejemplo, `MessageResponse` expresa que una respuesta de una operación de contraseña contiene un campo `message` de texto. FastAPI puede usar esos modelos para validar datos y describirlos en OpenAPI, la especificación que alimenta `/docs`.

Los modelos de **entrada** describen qué puede enviar el cliente. Los modelos de **salida** describen qué puede recibir. No son intercambiables: una petición de inicio de sesión puede contener contraseña, pero la respuesta no debe devolverla.

### `response_model`: una lista permitida

Al declarar `response_model=...` en una ruta, el endpoint indica su contrato de salida. Es parecido a una lista permitida: solo se publican los campos del modelo y los valores se validan contra sus tipos. Esto ayuda a evitar que un objeto de persistencia completo se filtre en la respuesta.

### Base de datos y DTO

TinyDB y SQLModel son piezas de persistencia usadas por distintas áreas del proyecto. Un **DTO** (objeto de transferencia de datos) es una forma limitada y pensada para la comunicación HTTP. La API transforma o proyecta datos de persistencia a DTO; no hace falta reconstruir la base de datos para mejorar una respuesta.

## 3. Decisiones y límites

- Se mantuvieron los routers y la arquitectura existentes; el trabajo se concentró en contratos de salida y sus verificaciones.
- Las respuestas de usuario son intencionalmente distintas: `POST /users` devuelve `UserRegistered` sin email; `/auth/me` devuelve el email de la cuenta autenticada; otros endpoints de usuarios usan `UserPublic` según sus reglas de acceso. Los modelos de salida no devuelven `hashed_password`.
- Records e incidentes usan modelos de respuesta para filtrar propiedades de almacenamiento. Las notas se representan con `NoteResponse` y pueden anidarse en una candidatura; no se anida el documento completo del usuario.
- En inventario, `SKUInMovementResponse` es una proyección pequeña del producto en un movimiento. `user_uuid` es opcional en las respuestas de movimientos y puede aparecer si existe: no se ha eliminado en este trabajo.
- Algunas entradas de incidentes permiten conservar el comportamiento histórico de validación HTTP 400. Por ello, no todas las entradas del proyecto comparten una política idéntica de campos extra; las reglas se adaptan al contrato de cada ruta.
- Los tres DELETE con HTTP 204 no tienen cuerpo. La exportación de análisis es CSV, no JSON. Para estas cuatro rutas `response_model=None` es correcto: significa que no hay modelo JSON, no que falte contrato.
- La serialización no es una auditoría completa de permisos. Un modelo limpio no vuelve segura una ruta que conceda acceso a quien no corresponde.
- No se cambió persistencia ni se añadieron relaciones ORM nuevas. No se verificaron servicios reales de correo o APIs externas.

## 4. Cómo verificar que funciona

Desde la raíz del repositorio, usa el Python del entorno del proyecto:

```bash
.venv/bin/python -m pytest services/api/tests
```

Resultado registrado durante Fase 3: **60 passed**.

OpenAPI se puede generar desde la aplicación y consultar en la interfaz interactiva `/docs`. Para una comprobación HTTP reproducible dentro del proceso, la Fase 3 usó `TestClient` y recursos temporales:

1. `POST /users`: HTTP 201; JSON con `id`, `is_active`, `role` y `created_at`, sin email ni secretos.
2. `POST /auth/forgot-password`: HTTP 200; JSON con `message`, incluso para un email que no tiene cuenta.
3. `GET /inventory/products`: HTTP 200; JSON con tipo lista. La base temporal estaba vacía, así que devolvió una lista vacía.

También se comprobó el inventario OpenAPI: **27 paths y 39 operaciones de dominio**. El informe técnico con el listado y los resultados está en `docs/serialization-audit.md`.

## 5. Glosario

- **API:** interfaz de comunicación entre programas.
- **Endpoint o ruta:** dirección y método HTTP que realiza una operación, como `GET /records`.
- **HTTP:** protocolo de petición/respuesta usado por clientes y servidores web.
- **JSON:** formato textual común para intercambiar objetos y listas.
- **Serialización:** conversión de datos del programa a un formato de transporte.
- **Pydantic:** biblioteca que valida datos y define modelos mediante clases y tipos.
- **Modelo de entrada:** forma permitida para los datos que manda el cliente.
- **Modelo de salida:** forma permitida para los datos que devuelve la API.
- **`response_model`:** configuración de FastAPI que declara el modelo de respuesta de una ruta.
- **DTO:** objeto pequeño que transporta los campos necesarios entre capas o por HTTP.
- **OpenAPI:** descripción legible por máquinas de rutas, parámetros y respuestas; `/docs` la presenta de forma interactiva.
- **TinyDB:** base de datos documental ligera usada por algunas áreas del backend.
- **ORM:** herramienta que representa tablas y filas como objetos del lenguaje; SQLModel integra modelos y SQL.
- **Allowlist:** lista explícita de campos que sí se permiten; suele ser más segura que intentar enumerar todos los campos que se deben ocultar.
- **204 No Content:** respuesta HTTP exitosa que, por definición, no incluye cuerpo.
- **CSV:** formato tabular de texto; no es JSON y necesita su propio tipo de contenido.

## En una frase

La API ahora declara con modelos qué datos entrega, en vez de depender de la forma accidental de los objetos internos; las pruebas comprueban que esos contratos sigan funcionando.
