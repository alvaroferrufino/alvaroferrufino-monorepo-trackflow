# Directorio de proveedores con TinyDB

**Nombre de la rama:** `feat/suppliers-directory-tinydb`

> Se incorpora un directorio de proveedores respaldado por TinyDB. La nota describe
> el cambio y el contrato visible en el código/documentación actual, no un despliegue.

## Qué problema resuelve

Una aplicación de logística necesita consultar qué proveedores existen y actualizar sus datos operativos. Un directorio central evita que cada pantalla mantenga su propia libreta. La analogía es un archivador común: varias personas consultan las fichas, mientras una regla compartida controla cómo se guardan.

El historial disponible relaciona esta rama con el commit `9f27bbc`, cuyo mensaje dice “add suppliers directory with TinyDB”. La existencia de componentes actuales en `services/api` permite explicar cómo está organizado el área, pero no prueba por sí sola qué contenido exacto tenía el primer commit.

## Conceptos básicos

- **Proveedor:** organización que ofrece un servicio o material.
- **Directorio:** conjunto organizado de fichas que se pueden consultar y mantener.
- **Persistencia:** conservar información después de que el programa se cierre; es guardar en un archivador, no dejar una nota solo en memoria.
- **TinyDB:** base de datos documental pequeña para Python que guarda sus datos en un archivo, en vez de requerir un servidor de base de datos separado.
- **CRUD:** abreviatura de crear, leer, actualizar y borrar; las cuatro operaciones habituales sobre fichas.
- **API REST:** estilo de comunicación por HTTP con recursos y operaciones; se parece a una ventanilla con formularios distintos según la gestión solicitada.
- **Validación:** control de que los datos cumplen reglas antes de almacenarlos.

## Piezas identificables

En el árbol actual del repositorio, `services/api/database.py` crea el acceso a TinyDB para proveedores y mantiene la tabla `suppliers`. `services/api/routes/suppliers.py` declara un router con prefijo `/suppliers` y contiene operaciones de API. `services/api/models.py` define los modelos y estados asociados a proveedores.

`services/api/data/suppliers.json` aparece como almacenamiento predeterminado documentado por el código. La ruta se puede configurar mediante `TRACKFLOW_SUPPLIERS_DB`, según el README de la API. El nombre de configuración se menciona solo como referencia técnica; nunca se muestra ni se requiere su valor.

`services/api/seed.py` ofrece datos iniciales para el directorio. Una semilla (seed) es una carga de registros de partida, como preparar algunas fichas para que un archivador no empiece necesariamente vacío. La existencia del archivo no demuestra que la semilla se haya ejecutado.

| Componente                             | Para qué sirve                                                                 |
| -------------------------------------- | ------------------------------------------------------------------------------ |
| `services/api/database.py`             | Abre TinyDB y selecciona la tabla de proveedores.                              |
| `services/api/routes/suppliers.py`     | Recibe solicitudes del directorio y delega en el almacenamiento.               |
| `services/api/models.py`               | Define formas y estados de datos usados por la API.                            |
| `services/api/data/suppliers.json`     | Archivo predeterminado de datos indicado por el código/README actual.          |
| `services/api/seed.py`                 | Contiene una carga inicial de proveedores.                                     |
| `services/api/tests/test_suppliers.py` | Pruebas automatizadas del flujo de proveedores que se leen en el árbol actual. |

**Puertos:** no se documenta un puerto independiente para el directorio. Es una función expuesta por la API existente, no evidencia de un servicio separado.

## Operaciones documentadas

El README vigente de la API enumera creación, listado con filtros opcionales por país y categoría, consulta individual, modificación de tarifa, modificación de estado y borrado. El código del router usa el prefijo `/suppliers`.

La guía también documenta controles para campos como país/moneda, categorías y tarifa positiva, así como la generación de `updated_at` por el servidor. En el test actual `test_suppliers.py` se comprueba el flujo de alta, filtro, cambio de tarifa/estado y borrado; también aparecen casos de entradas rechazadas, elemento inexistente y autenticación para escritura.

Estos son hechos sobre archivos presentes ahora. No se infiere aquí que todos los detalles fueran parte exacta del commit inicial `9f27bbc`.

## Diagrama y lectura desde cero

```text
 [Cliente: pantalla u otro programa]
           |
           | petición HTTP a /suppliers
           v
      [Router de proveedores]
           |
           | valida y dirige la operación
           v
     [Lógica / modelos API]
           |
           | consulta o guarda ficha
           v
    [Tabla suppliers de TinyDB]
           |
           v
    [Archivo de datos local]

    [Seed] ---> registros de partida
```

Cómo leerlo:

1. Una pantalla u otro programa hace una solicitud. El cliente es quien inicia la conversación.
2. El router es la recepción: identifica que la petición pertenece a proveedores.
3. Los modelos describen qué forma tiene la ficha y ayudan a controlar los datos.
4. La capa de base de datos abre TinyDB y accede a la tabla correspondiente.
5. TinyDB conserva las fichas en un archivo; el dibujo no implica un servidor separado.
6. La seed puede aportar registros de inicio, pero la flecha no significa que se ejecute sola al arrancar.

El diagrama representa la estructura de código documentada, no confirma una petición ejecutada ni un entorno desplegado.

## Decisiones y fuera de alcance

- TinyDB reduce la infraestructura necesaria para un directorio pequeño: se mantiene en archivos y no exige administrar un servidor de base de datos dedicado.
- El costo de esa sencillez es que no se debe asumir que sea la mejor opción para cualquier volumen, concurrencia o requisito de operación.
- Separar router de acceso a datos permite que la ruta HTTP no sea también responsable directa de conocer todos los detalles del archivo.
- Las reglas de validación pertenecen al contrato de entrada: rechazar categorías o tarifas no aceptables evita guardar fichas incoherentes.
- El `updated_at` generado por el servidor ayuda a registrar cuándo se actualizó una ficha, sin confiar en la hora enviada por el cliente.
- No se atribuye un puerto nuevo ni proceso autónomo al directorio.
- No se declara que una seed se haya ejecutado ni se presentan valores de configuración o credenciales.
- No se infiere concurrencia segura, copias de seguridad, replicación o alta disponibilidad a partir del uso de TinyDB.
- No se confunde TinyDB con SQLite; son tecnologías distintas, aunque ambas pueden almacenar datos localmente.

## Evidencia y verificación

La evidencia histórica consultada es el commit `9f27bbc` y su mensaje “add suppliers directory with TinyDB”. El README actual de `services/api/README.md` describe el CRUD y su almacenamiento. El test actual `services/api/tests/test_suppliers.py` contiene casos que comprueban operaciones y validaciones.

Leer las pruebas permite afirmar que existen expectativas automatizadas para esos casos; no significa que se hayan ejecutado en esta sesión ni que pasaran. El commit confirma que el cambio se registró; no acredita despliegue ni estado operativo actual.

Una validación completa requeriría ejecutar la suite de API en un entorno controlado y comprobar el resultado. Esta nota no publica ni lee secretos, archivos `.env` o valores de conexión. No se afirma que se haya realizado dicha ejecución.

## Aprendizajes concretos

- La persistencia transforma una ficha temporal en un registro que sobrevive al proceso.
- Elegir TinyDB simplifica el montaje, pero obliga a pensar si el uso esperado seguirá siendo pequeño y local.
- CRUD es una forma útil de revisar que un directorio cubra el ciclo de vida de las fichas.
- Filtros permiten encontrar grupos sin descargar mentalmente todo el archivador.
- Validar en el servidor evita depender de que todos los clientes se comporten correctamente.
- Un almacenamiento configurable facilita aislar datos de prueba, pero sus valores no deben copiarse a documentación pública.
- La tabla de proveedores debe mantenerse aislada de otras tablas y datos ajenos.
- Un archivo seed es código preparado; su mera presencia no equivale a ejecución.
- Conviene diferenciar evidencia de código, evidencia de commit y evidencia de ejecución.
- Un API CRUD no es un servicio independiente si forma parte de la API existente.

## Preguntas de entrevista

**¿Qué es TinyDB y por qué usarlo aquí?**

**Respuesta sencilla:** es como un archivador pequeño guardado en un archivo. Evita levantar una oficina de base de datos aparte para un directorio sencillo.

**Respuesta profesional:** TinyDB es una base documental embebida para Python que persiste documentos en archivos. Reduce operación e infraestructura para un caso de escala modesta, con límites distintos a un motor servidor.

**¿Qué significan las operaciones CRUD?**

**Respuesta sencilla:** crear una ficha, leerla, cambiarla o quitarla.

**Respuesta profesional:** CRUD agrupa Create, Read, Update y Delete, operaciones que el directorio expone mediante rutas de API para gestionar el ciclo de vida del proveedor.

**¿Por qué validar tarifa y categorías en el servidor?**

**Respuesta sencilla:** porque no todas las personas usan la misma pantalla; el archivador debe comprobar la ficha al recibirla.

**Respuesta profesional:** la validación del lado servidor mantiene invariantes independientemente del cliente y devuelve errores controlados para payloads fuera del contrato.

**¿Qué demuestra el test de proveedores?**

**Respuesta sencilla:** describe casos que el programa debería cumplir; solo al ejecutarlo sabemos si los cumple hoy.

**Respuesta profesional:** el test define expectativas sobre CRUD, filtros, validación, recursos ausentes y autorización. Su presencia no es evidencia de una ejecución exitosa sin salida asociada.

## Resumen final

La rama `feat/suppliers-directory-tinydb` registra la incorporación del directorio. El repositorio actual muestra almacenamiento TinyDB y una API de proveedores; no se confirma aquí puerto dedicado, despliegue ni resultado de pruebas ejecutadas.

## Lectura de una ficha de ejemplo

Una ficha de proveedor suele reunir datos de identificación y operación. El test actual utiliza nombre, país, categorías, tarifa por envío, moneda y estado como ejemplo de payload. **Payload** significa el paquete de datos que viaja en una petición; es el sobre con el formulario que la ventanilla debe procesar.

El ejemplo del test no es necesariamente un proveedor real. Sus valores sirven para probar el contrato y no deben presentarse como datos de negocio de Trackflow. Asimismo, el hecho de que el test incluya una tarifa positiva no prueba cómo se comportan todas las monedas o reglas no representadas en esa suite.

## Límites prácticos de una base en archivo

Guardar en un archivo es sencillo de inspeccionar y respaldar, pero no elimina las preguntas de operación. Hay que pensar quién escribe al mismo tiempo, cómo se hacen copias, qué ocurre si el proceso se interrumpe y cómo se migra la información al crecer.

Una **migración** es mover o transformar los datos cuando cambia el diseño o el motor. TinyDB puede ser apropiada para un uso pequeño, pero el commit no constituye una evaluación formal de rendimiento ni una promesa de escalabilidad. Esas decisiones dependen de volumen, concurrencia y requisitos reales.

## Secuencia de una solicitud de alta

1. El cliente prepara campos y envía una solicitud a la API.
2. El router identifica la operación de proveedores.
3. Los modelos/reglas comprueban que la ficha sea válida.
4. El almacenamiento guarda la ficha en la tabla correspondiente.
5. La respuesta permite al cliente conocer el resultado.

Los tests del árbol actual describen partes de esta secuencia, pero aquí no se afirma que se haya observado una ejecución reciente.

## Revisión segura de configuración

La ruta de base de datos puede configurarse mediante el nombre de variable documentado en el README. Para explicar arquitectura basta mencionar el nombre de la opción; no se necesita leer ni divulgar su valor. Las pruebas pueden aislar el archivo temporalmente, evitando mezclar sus registros con los de desarrollo.

Una buena práctica es mantener secretos fuera de Git, no imprimir el entorno completo y usar datos de prueba ficticios. La nota no reproduce contenido de archivos locales de configuración.

## Ideas para extender las pruebas, no afirmaciones de trabajo realizado

- Revisar el comportamiento si dos clientes actualizan la misma ficha de forma cercana.
- Comprobar que una eliminación seguida de consulta devuelve el contrato esperado.
- Añadir pruebas para compatibilidad de almacenamiento si se cambia el formato de los documentos.
- Medir el volumen y el tiempo de respuesta antes de decidir si se necesita otro motor.
- Verificar que la semilla sea repetible y no duplique registros si se ejecuta más de una vez.

Estas son líneas posibles de evaluación futura. No se afirma que formen parte de los tests existentes ni que se hayan implementado.
