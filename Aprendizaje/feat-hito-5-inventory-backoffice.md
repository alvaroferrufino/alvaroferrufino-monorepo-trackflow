# Interfaz administrativa de inventario

**Nombre de la rama:** `feat/hito-5-inventory-backoffice`

> La referencia principal es el commit `a248e9e` y los archivos de su diff.
> La presencia de pruebas no se presenta como resultado de ejecución.

## 1. Objetivo explicado de forma sencilla

Un backoffice es la zona de trabajo interna que usa el personal de una empresa.
Para inventario, ofrece pantallas para consultar y registrar movimientos.
Es parecido a una ventanilla: el personal pide una operación y la pantalla la tramita.
La interfaz no debería editar directamente la base de datos.
Una API es el intermediario que recibe solicitudes estructuradas y responde.

## 2. Cambio registrado

El commit `a248e9e` se titula “feat(backoffice): implement inventory management UI and tests”.
El resumen registra 28 archivos, 1614 líneas añadidas y una eliminada.
El trabajo se centra en `uis/backoffice/` y documentos de briefing relacionados.
El diff añade páginas y scripts para vistas de inventario y pedidos.
También incorpora una capa de acceso a API, autenticación y pruebas de interfaz.

Entre las rutas visibles del commit están:

- `uis/backoffice/inventory/products/index.html` y `products.js`.
- `uis/backoffice/inventory/orders/index.html` y `orders.js`.
- `uis/backoffice/inventory/orders/inbound/index.html` y `inbound.js`.
- `uis/backoffice/inventory/orders/outbound/index.html` y `outbound.js`.
- `uis/backoffice/lib/api-config.js` y `inventory-api.js`.
- `uis/backoffice/lib/auth.js` y `inventory-guard.js`.
- Pruebas bajo `uis/backoffice/tests/`.
- Cambios a `uis/backoffice/index.html`, `README.md` y configuración de entorno de ejemplo.

El resumen añade dos briefings en `Briefing/` sobre inventario y backoffice.
No se afirma que el commit añada una base de datos ni un puerto dedicado.

## 3. Funcionalidad visible en el código

La capa `inventory-api.js` expone operaciones para listar productos y pedidos.
También define acciones para registrar pedidos de entrada y salida.
Un pedido de entrada representa mercancía que llega al inventario.
Un pedido de salida representa mercancía que se prepara para salir.
La vista de entrada valida cantidad entera positiva antes de enviar.
El código comprueba que el SKU elegido corresponda al almacén seleccionado.
SKU significa identificador de un artículo o variante dentro del inventario.
El cliente de API adjunta un token Bearer si hay uno disponible.
Bearer es un formato en que la petición presenta un token como credencial.
Si la respuesta es 401, el cliente limpia el token y redirige al inicio de sesión.
El código traduce errores HTTP a mensajes legibles para la pantalla.

Estas observaciones se apoyan en los archivos del commit, no en una ejecución actual.
No se afirma que cada flujo complete una operación contra una API en vivo.

## 4. Piezas y analogías

HTML define la estructura de una página, como el esqueleto de una pantalla.
JavaScript añade acciones, como cargar datos o responder a un botón.
CSS controla presentación visual, como colores y disposición.
La capa `inventory-api.js` funciona como mensajero entre la pantalla y API.
La autenticación añade una credencial a las solicitudes cuando está disponible.
Una guardia de ruta es como una puerta que exige sesión antes de mostrar una vista.
Un test automatizado es una lista de comprobación ejecutada por un programa.

## 5. Diagrama ASCII

```text
Personal de backoffice
          |
          v
Pantalla de productos / pedidos
          |
          v
Cliente inventory-api.js
          |
          +---- token disponible -> cabecera Authorization
          |
          v
API de inventario existente
          |
          v
Respuesta de datos o error
          |
          v
La pantalla actualiza estado y mensaje

Pruebas de interfaz/API simulada ---> verifican escenarios seleccionados
```

### Lectura paso a paso

1. El personal abre una página de inventario del backoffice.
2. El JavaScript de esa página solicita información al cliente de API.
3. El cliente añade credencial si la sesión tiene token.
4. La API responde con datos o con un error HTTP.
5. La interfaz representa el resultado con mensajes y controles.
6. Las pruebas ejercitan escenarios seleccionados, algunos con respuestas controladas.
7. El dibujo describe el diseño; no prueba que un servidor real estuviera disponible.

## 6. Decisiones que se ven en el cambio

- La interfaz separa pantallas y funciones de acceso a la API.
- El usuario trabaja con formularios y vistas, no con SQL directo.
- Se comprueba la cantidad antes de enviar la recepción.
- Se gestiona explícitamente el caso de sesión no autorizada (401).
- Se agregan pruebas para la API de inventario y vistas restantes.
- El commit también actualiza documentación de backoffice y briefings.
- No se inventa un puerto: el commit no define uno exclusivo para inventario.

## 7. Alcance que queda fuera

- No se afirma que se haya creado una API backend en este commit.
- No se afirma que la API relacionada estuviera desplegada o disponible.
- No se incluyen credenciales ni valores privados del archivo de ejemplo.
- No se afirma que las pruebas del commit se hayan ejecutado en este entorno.
- No se proporciona un conteo de pruebas aprobadas.
- No se confunde una respuesta simulada con una operación real de almacén.
- No se adjudican resultados de despliegue ni puertos del entorno.

## 8. Evidencia de verificación y límites

El historial local muestra `a248e9e` en `origin/feat/hito-5-inventory-backoffice`.
El mensaje identifica UI de inventario y pruebas como propósito.
El resumen Git acredita 28 rutas y los conteos de inserciones/eliminaciones.
La inspección de `inventory-api.js` confirma las operaciones y manejo de error descritos.
La inspección de `inbound.js` confirma validaciones de cantidad y selección.
La presencia de archivos bajo `tests/` confirma que existen casos automatizados.
No se consultó una salida de ejecución de esas pruebas para este commit.
Por ello, no se afirma que pasaran, cuántas pasaran o qué cobertura lograran.
El historial tampoco demuestra que una operación se completara contra API real.

Una verificación actual debería ejecutar las pruebas según el README vigente,
y distinguir entre pruebas unitarias con respuestas controladas y pruebas integradas.
Esta nota conserva esa distinción y no atribuye resultados que no vio.

## 9. Aprendizajes

- Una pantalla administrativa puede simplificar el trabajo sin exponer la base de datos.
- La capa cliente centraliza cabeceras, rutas y traducción de errores.
- Una respuesta 401 indica falta de autorización válida, no éxito de acceso.
- Validar datos en el navegador mejora la experiencia; el servidor también debe validar.
- El estado de la interfaz debe comunicar tanto éxito como fallo.
- Las pruebas pueden simular API; hay que declarar qué capa cubren.
- Un archivo de prueba presente no demuestra que se ejecutara.

## 10. Preguntas de entrevista

**¿Qué valor aporta un backoffice de inventario?**

**Respuesta sencilla**
Permite al equipo consultar y registrar movimientos desde pantallas de trabajo.

**Respuesta profesional**
La rama añade vistas de productos y pedidos, además de operaciones de entrada/salida
encapsuladas en un cliente de API. La interfaz evita operar directamente sobre la base
de datos y traduce respuestas en estados comprensibles para el usuario.

**¿Por qué separar `inventory-api.js` de las páginas?**

**Respuesta sencilla**
Para que las pantallas tengan un mensajero común para hablar con la API.

**Respuesta profesional**
Centralizar solicitudes, token y conversión de errores evita duplicar ese comportamiento
en cada vista y facilita probar la interacción por separado.

**¿Qué demuestra el commit sobre las pruebas?**

**Respuesta sencilla**
Que se añadieron archivos de pruebas; no que hayan pasado.

**Respuesta profesional**
El diff incluye pruebas automatizadas, pero no se consultó un log de ejecución asociado.
Para afirmar aprobación se requiere salida de runner o CI y precisar qué escenarios cubre.

## 11. Resumen final

La rama `feat/hito-5-inventory-backoffice` añade pantallas, cliente API y pruebas.
El commit `a248e9e` documenta 28 archivos afectados.
La evidencia confirma cambios en el código, no ejecución satisfactoria ni despliegue.
