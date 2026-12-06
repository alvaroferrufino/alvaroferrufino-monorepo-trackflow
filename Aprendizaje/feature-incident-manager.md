# Gestor central de incidencias y datos iniciales

**Nombre de la rama:** `feature/incident-manager`

> Esta rama se registra en Git como incorporación de un gestor central de incidencias
> y una semilla. Los detalles que siguen se contrastan con el código visible actual.

## Qué se construyó

El historial consultado contiene el commit `2b0f595`, con el mensaje “add centralized incident manager and seed”. El propósito es reunir el tratamiento de incidencias en una API común y disponer de un mecanismo para datos iniciales.

Una **incidencia** es una ficha que describe un problema. Un **gestor centralizado** es la oficina común que recibe las fichas y aplica las mismas reglas, en vez de permitir que cada pantalla invente las suyas. Una **semilla** (seed) es un conjunto de datos que puede cargarse para preparar un punto de partida conocido.

En el código actual se pueden reconocer una base TinyDB propia para registros de incidentes, rutas API, modelos asociados y una prueba dedicada al gestor. Estos detalles explican el sistema presente, pero no se presentan como diff íntegro del commit histórico si no está confirmado por el mensaje solamente.

## Piezas y términos desde cero

| Pieza actual                                      | Explicación sencilla                                                                                                  |
| ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `services/api/incidents_database.py`              | Abre el archivo TinyDB que utiliza el gestor.                                                                         |
| `services/api/routes/incidents.py`                | Recibe solicitudes relacionadas con incidencias.                                                                      |
| `services/api/incident_models.py`                 | Describe la forma de los datos de incidencia.                                                                         |
| `services/api/tests/test_incident_manager_api.py` | Comprueba contratos de API del gestor en pruebas.                                                                     |
| `services/api/tests/test_incident_seed.py`        | Comprueba comportamientos asociados a la carga de datos iniciales.                                                    |
| `services/api/data/incidents.json`                | Archivo de datos que aparece en el árbol actual; no se afirma aquí su estado o contenido.                             |
| `services/api/seed.py`                            | Semilla del directorio de proveedores; no se debe confundir automáticamente con la semilla del gestor de incidencias. |

La distinción final importa: el nombre de un archivo `seed.py` no basta para afirmar qué semilla corresponde a qué dominio. La prueba `test_incident_seed.py` aporta contexto específico y debe leerse junto con `incidents_database.py`.

**TinyDB** es una base de datos documental que guarda datos en archivos. Se parece a un archivador electrónico sencillo: no exige un servidor de base de datos separado. **API** es una puerta reglada por la que otras piezas hacen solicitudes. **Modelo** es una plantilla que dice qué campos puede tener una ficha.

## Operaciones descritas por las pruebas presentes

El archivo `services/api/tests/test_incident_manager_api.py` muestra expectativas de creación, consulta, filtrado, resumen, cambio de estado y errores para entradas incorrectas o recursos ausentes. En esos tests se ven estados `open`, `in_progress`, `resolved` y `discarded`, además de validaciones de título, categoría, origen y sucursal/branch.

La prueba comprueba también que la creación normal inicia en `open`, que una transición no permitida recibe un error y que el resumen cuenta grupos por estado, categoría, origen y branch. Otro caso verifica autorización cuando la configuración de autenticación la exige y modo local cuando está desactivada.

Estos puntos son comportamiento esperado por el test actual. No significan que ejecutamos el test en esta tarea ni que el comportamiento se haya verificado en producción.

## Diagrama y cómo leerlo

```text
 [Cliente: interfaz u otro programa]
                 |
                 | solicitud de incidencia
                 v
       [Ruta API de incidencias]
                 |
                 | valida campos y transición
                 v
       [Gestor / reglas comunes]
                 |
                 | lee, crea o actualiza
                 v
       [TinyDB: datos persistidos]
                 |
                 +------> [Resumen agregado]

 [Semilla] ----> [datos iniciales preparados]
```

Lectura paso a paso para una persona nueva:

1. El cliente puede ser una pantalla o un programa que necesita registrar un caso.
2. La ruta API es la recepción; identifica el tipo de petición y comprueba los datos recibidos.
3. El gestor concentra reglas, como el estado inicial permitido y las transiciones.
4. TinyDB conserva las fichas para que no desaparezcan al cerrar el proceso.
5. El resumen cuenta incidencias por grupos, sin que la persona tenga que revisar una a una.
6. La semilla aparece como preparación separada; su presencia no significa que se ejecute automáticamente.

El diagrama es una vista conceptual derivada de código y pruebas; no atribuye puerto, despliegue ni ejecución observada.

## Decisiones y qué quedó fuera

- Centralizar reglas evita que clientes distintos creen incidencias con condiciones incompatibles.
- Separar rutas HTTP y persistencia permite cambiar el acceso a los datos sin poner toda la lógica en la recepción.
- Estados explícitos permiten explicar el avance del caso; las transiciones evitan saltos no deseados según las pruebas.
- Un resumen agregado ayuda a conocer carga y distribución sin inspeccionar cada ficha manualmente.
- TinyDB simplifica el entorno, pero no se declara aptitud para alta concurrencia, replicación o producción a gran escala.
- Las semillas deben ser controladas y aisladas para no confundir datos de prueba con datos de trabajo.
- No se afirma que el seed del gestor y el seed de proveedores sean el mismo mecanismo.
- No se inventa un puerto de API para esta rama; la evidencia examinada no lo fija.
- No se publican valores de configuración, tokens ni secretos.
- No se afirma que se haya ejecutado la semilla, desplegado el servicio o corrido la suite.

## Evidencia y sus límites

La evidencia histórica es el commit `2b0f595` y el mensaje asociado. La evidencia técnica complementaria es el código y los tests que existen ahora en `services/api/`. El test es una descripción ejecutable de expectativas, no un reporte de ejecución.

La prueba de API contiene casos detallados para operaciones y validaciones; la prueba de seed muestra aislamiento de archivos de datos en su código. Aun así, sin salida de una ejecución asociada no afirmamos que todos pasaran. El historial confirma que hubo un commit con ese propósito, no que esté desplegado.

Una verificación reproducible debería ejecutarse con los datos aislados del test y registrar el resultado para el SHA exacto. Esta nota no consulta `.env` ni imprime claves. La documentación evita revelar secretos incluso cuando se habla de configuración.

## Qué se aprendió

- Centralizar no significa meter todo en un archivo: significa tener un punto compartido para reglas comunes.
- Los estados de una incidencia forman un pequeño flujo de trabajo y deben tener transiciones definidas.
- Un endpoint que crea una ficha debería validar contenido y estado inicial, no aceptar cualquier combinación por comodidad.
- El resumen y el listado responden preguntas diferentes: uno cuenta grupos y el otro entrega registros.
- Un test de integración puede comprobar varias piezas juntas: petición, autenticación, reglas y persistencia.
- Aislar una base temporal en pruebas evita alterar datos de trabajo.
- Una semilla es un mecanismo de preparación, no una prueba de que los datos ya estén cargados.
- Las ramas con nombres parecidos pueden tener cambios de negocio diferentes; el nombre y el commit son contexto, no sustituyen al código.
- TinyDB reduce operación, pero también impone límites que deben considerarse según crecimiento y concurrencia.
- La prueba de modo autenticado y modo local ayuda a distinguir configuración de entorno de reglas del dominio.
- Explicar los límites de la evidencia protege contra afirmaciones no demostradas.

## Preguntas de entrevista

**¿Por qué centralizar la gestión de incidencias?**

**Respuesta sencilla:** para que todas las pantallas usen las mismas reglas, como acudir a una oficina común en vez de recibir instrucciones distintas en cada mostrador.

**Respuesta profesional:** concentrar operaciones de dominio evita divergencia entre clientes, facilita aplicar validación y transiciones coherentes, y ofrece un contrato reutilizable mediante API.

**¿Para qué sirve una semilla?**

**Respuesta sencilla:** prepara unas fichas conocidas para empezar a trabajar o probar, como llenar el archivador con ejemplos.

**Respuesta profesional:** una seed inicializa un conjunto controlado de datos. Debe ser repetible, estar aislada del entorno real y tener efectos claramente definidos.

**¿Por qué impedir ciertas transiciones de estado?**

**Respuesta sencilla:** porque un caso no debería saltar de cualquier etapa a otra sin respetar el proceso.

**Respuesta profesional:** un grafo de transiciones explícito preserva invariantes del flujo. La API puede rechazar cambios inválidos con errores de contrato en vez de persistir un estado inconsistente.

**¿Qué prueba el test del gestor y qué no?**

**Respuesta sencilla:** muestra qué comportamientos se quieren comprobar; sin ejecutarlo no sabemos si pasó, y aunque pase no demuestra un despliegue.

**Respuesta profesional:** el test define escenarios de integración para CRUD, filtros, estados, resumen, validación y autenticación. Su existencia no equivale a un resultado exitoso ni a evidencia de producción.

## Resumen final

La rama `feature/incident-manager` se documenta como la adición de un gestor común y mecanismo de datos iniciales. El código actual aclara la organización API/TinyDB y los contratos que los tests describen. No se afirma puerto nuevo, ejecución de seed, resultado de pruebas ni despliegue.

## Vocabulario del flujo de trabajo

- **Transición:** cambio de un estado a otro, como pasar de abierto a en progreso. Una transición permitida depende de las reglas del sistema.
- **Resumen:** conteo calculado a partir de muchas fichas; no es lo mismo que una lista completa.
- **Aislamiento de prueba:** separar los datos de un test de los datos normales, como ensayar con un archivador temporal.
- **Autorización:** decisión sobre si una persona identificada puede hacer una operación. Es diferente de autenticación, que comprueba quién es.
- **HTTP:** protocolo de mensajes usado entre cliente y servidor; define solicitudes y respuestas.
- **Código de estado:** número que resume el resultado HTTP, como éxito, dato incorrecto o recurso ausente.

Estos conceptos ayudan a interpretar las expectativas presentes en el test. No certifican que el sistema desplegado aplique exactamente esas condiciones.

## Aislar datos durante una prueba

El test API muestra que crea un directorio temporal y redirige la ubicación de almacenamiento del gestor a un archivo de ese espacio. Al terminar, cierra el cliente y elimina los recursos temporales. La idea es que una prueba no cambie los datos habituales y que el siguiente ensayo empiece limpio.

La prueba de seed también trabaja con ubicaciones temporales y comprueba que una operación relacionada con incidencias no borre la tabla de proveedores que se había preparado aparte. Esto enseña una regla importante: una función de inicialización debe limitar sus efectos al conjunto de datos que le pertenece.

Describir el contenido del test no equivale a decir que lo ejecutamos en esta edición documental.

## Ejemplo cotidiano de estados

Piensa en una solicitud de reparación: primero queda abierta, después alguien trabaja en ella y finalmente se resuelve o descarta. Si una regla no permite saltar de «abierta» directamente a «resuelta» en cierta condición, la API debería rechazar el salto. Los tests actuales incluyen un ejemplo de transición inválida.

El ejemplo solo ayuda a entender estados. No representa una política universal ni una afirmación de que todos los procesos de incidencias del monorepo compartan el mismo vocabulario.

## Preguntas para una revisión posterior

- ¿Qué política define quién puede modificar una incidencia y en qué estados?
- ¿La semilla puede repetirse sin duplicar datos, y cómo se demostraría?
- ¿Qué estrategia conviene si el archivo TinyDB recibe escrituras concurrentes?
- ¿Cómo se conservaría el historial de cambios de estado si hiciera falta auditoría?
- ¿Qué campos del resumen conviene mostrar sin exponer detalles de cada caso?

Son preguntas de diseño para evaluación futura, no tareas declaradas como completadas en esta rama.
