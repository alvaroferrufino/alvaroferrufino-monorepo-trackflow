# Analizador de incidencias

**Nombre de la rama:** `feat/incident-analyzer`

> Resultado documentado: una biblioteca compartida para leer incidencias, calcular
> métricas y exportar resultados, con formas de uso desde consola y servicios.

## Qué problema resuelve

Una lista de incidencias es difícil de entender mirando fila por fila. El analizador convierte esas filas en datos revisados y resúmenes agregados. Una analogía sencilla: una persona cuenta las hojas de un archivador, separa las que están completas de las que tienen errores y prepara un resumen por categoría.

El historial disponible identifica el commit `1589228`, cuyo mensaje anuncia una CLI, API e interfaz backoffice para el analizador. La documentación actual del paquete permite explicar las piezas funcionales que existen en el repositorio, pero no demuestra que todas estuvieran exactamente en ese commit ni que hoy estén desplegadas.

## Conceptos desde cero

- **Incidencia:** ficha que registra un problema.
- **CLI (interfaz de línea de comandos):** forma de pedir una tarea escribiendo una orden en una terminal; como dar instrucciones por escrito a una persona operadora.
- **API:** conjunto de puertas y reglas para que otro programa pida operaciones y reciba resultados.
- **Backoffice:** pantalla interna de gestión, no necesariamente visible al público.
- **Biblioteca compartida:** código reutilizable que distintas partes llaman, en lugar de copiar la misma receta varias veces.
- **Métrica:** número que resume un grupo de registros, como cuántos casos válidos hay.
- **Exportar:** guardar resultados en un formato que otro programa pueda leer.

## Piezas reales del repositorio

El README de `packages/incident_analyzer/` describe los módulos `parser`, `metrics` y `exporter` y documenta su uso desde Python. El mismo README identifica `scripts/analyze.py` como vía de consola y señala las pruebas ubicadas en `packages/incident_analyzer/tests`.

La API está bajo `services/api`; su README indica que reutiliza el paquete para validar, calcular y exportar, evitando duplicar la lógica de la CLI. La documentación vigente del área también menciona una interfaz de backoffice, pero no usamos esa mención como prueba de su estado de ejecución.

| Pieza                                    | Papel explicado sin jerga                                   |
| ---------------------------------------- | ----------------------------------------------------------- |
| `packages/incident_analyzer/parser.py`   | Lee las filas y separa registros aceptables de inválidos.   |
| `packages/incident_analyzer/metrics.py`  | Cuenta y agrupa los registros válidos.                      |
| `packages/incident_analyzer/exporter.py` | Escribe las métricas en un CSV nuevo.                       |
| `scripts/analyze.py`                     | Permite invocar el análisis desde una terminal.             |
| `services/api/`                          | Ofrece acceso por API y reutiliza la biblioteca compartida. |
| `packages/incident_analyzer/tests/`      | Contiene pruebas de parser y métricas según el README.      |
| `incidents-analysis/` y `docs/`          | Aportan briefing y especificación documentada.              |

Los nombres de módulos son los descritos por el README y el árbol actual. No afirmamos que cada archivo se modificara en el commit inicial.

**Puertos:** esta nota no atribuye un número de puerto a la rama. Un puerto es una puerta de red numerada; la evidencia del commit consultado no especifica una.

## Cómo leer el diagrama

```text
            [CSV de incidencias]
                  |
                  v
           [parser: valida filas]
                  |
          +----------+----------+
          |                     |
      válidas y errores       conteos de errores
          |                     |
          v                     v
    [metrics: agrupa]       [informe de calidad]
          |
          v
    [exporter: CSV de métricas]
          ^
          |
     +----------+-----------+
     |                      |
 [CLI]                 [API / interfaz]
```

Lectura paso a paso:

1. El CSV es la hoja de entrada; no se modifica por el mero hecho de leerla.
2. El parser comprueba formato y valores y produce registros y recuentos de errores.
3. La parte `metrics` resume las incidencias válidas mediante cantidades y grupos.
4. El exporter puede convertir el resultado a otro CSV, según la documentación del paquete.
5. CLI y API son maneras distintas de pedir el trabajo; la documentación dice que comparten lógica.
6. La pantalla de backoffice mencionada por el commit es una forma de interacción, pero aquí no se dibuja como conexión HTTP concreta porque no tenemos evidencia de rutas o puertos de esa interfaz.

Es un esquema conceptual basado en documentación disponible, no una captura de ejecución ni un plano de red.

## Contrato de datos: contexto documentado

`docs/INCIDENTS_SPEC.md` describe para una fase del analizador un CSV con cabecera definida, campos obligatorios y opcionales, reglas para fecha, almacén, tipo de cliente, categoría, estado y puntuación. También explica que algunas filas inválidas se excluyen de métricas principales y se contabilizan por tipo de error.

Ese contrato sirve para aprender por qué validar antes de calcular: si una fecha o categoría está mal escrita, mezclarla sin control puede producir un resumen engañoso. No debe suponerse que cada detalle de esa especificación corresponde al commit `1589228` sin revisar su diff.

El README del paquete también recalca una propiedad importante: los correos se validan, pero no se guardan en los objetos resultantes, imprimen ni exportan; la exportación contiene métricas agregadas. Se explica como comportamiento de la documentación actual, no como resultado de una auditoría de privacidad de toda la aplicación.

## Decisiones y límites

- La lógica analítica compartida evita mantener dos implementaciones independientes para consola y API.
- Separar parser, métricas y exportación hace más fácil localizar si un problema está en la lectura, el cálculo o la escritura.
- La CLI facilita tareas manuales o automatizadas; la API permite integrar otro software; una pantalla ayuda a personas que prefieren controles visuales.
- La evidencia no demuestra rutas HTTP específicas, puertos concretos, autenticación ni despliegue de esta rama.
- No se afirma que la pantalla de backoffice tenga funcionalidades distintas de las nombradas en el commit.
- No se da por ejecutada la suite solo porque el README mencione un comando de pruebas.
- No se afirma que `results.csv` sea salida actual de esta rama; la guía indica que exportar crea un archivo y no reemplaza uno existente.
- La rama `feat/incident-analyzer-briefing` describe ajustes posteriores de validación/documentación; no mezclar ambos alcances.

## Comprobaciones y qué significan

La evidencia histórica de esta nota es el commit `1589228` y su mensaje “add incident analyzer CLI, API and backoffice UI”. El README del paquete documenta un comando de pruebas unitarias, pero no tenemos un registro de ejecución asociado al commit consultado.

Para conocer el contrato general, se puede leer `docs/INCIDENTS_SPEC.md` y `packages/incident_analyzer/README.md`. Eso verifica qué dicen los documentos presentes en el árbol actual; no prueba que el código haya pasado pruebas ni que esa documentación sea idéntica a la de entonces.

Una comprobación completa debería ejecutar las pruebas en el entorno elegido y conservar su salida vinculada al commit. No la presentamos aquí como realizada. Tampoco se hizo una afirmación de respuesta HTTP ni de despliegue.

## Aprendizajes concretos

- Compartir una función de negocio evita que la consola y la API calculen cifras distintas por accidente.
- Separar leer, calcular y exportar hace el flujo más comprensible y cada parte más fácil de verificar.
- Datos inválidos no deben desaparecer sin dejar rastro: contar errores ayuda a entender la calidad de la entrada.
- Un resumen agregado puede ser más útil y contener menos detalle sensible que exportar todas las filas.
- Tener CLI, API y pantalla no significa duplicar el núcleo: cada canal puede llamar a la misma biblioteca.
- La existencia de un test no equivale a que haya sido ejecutado; la salida de ejecución es evidencia diferente.
- Un contrato de datos debe documentar campos, valores permitidos y reacción ante errores.
- Un diagrama debe evitar sugerir rutas o conexiones no respaldadas.
- La nota de una rama debe diferenciar creación inicial y cambios posteriores.

## Preguntas de entrevista

**¿Por qué separar el parser de las métricas?**

**Respuesta sencilla:** primero reviso que las fichas estén bien escritas; después cuento lo que dicen. Es más fácil encontrar el error así.

**Respuesta profesional:** separar parsing y agregación establece responsabilidades claras: el parser normaliza y valida entradas, mientras la capa de métricas opera sobre registros aceptados. Esto permite probar cada contrato por separado.

**¿Por qué ofrecer una CLI y una API?**

**Respuesta sencilla:** una sirve para pedir el trabajo desde la terminal y otra para que otro programa lo solicite.

**Respuesta profesional:** son adaptadores para consumidores distintos. Reutilizar la biblioteca de dominio reduce duplicación y mantiene coherentes los cálculos.

**¿Qué significa exportar métricas agregadas?**

**Respuesta sencilla:** guardar un resumen de cantidades, no necesariamente copiar todas las fichas una por una.

**Respuesta profesional:** la capa de exportación serializa resultados derivados en CSV. Según el README actual, el exportador escribe métricas agregadas en un archivo nuevo y no sobrescribe uno existente.

**¿Qué evidencia hace falta para decir que las pruebas pasaron?**

**Respuesta sencilla:** hay que ejecutar el comando y ver que termina sin errores; que aparezca escrito en una guía no basta.

**Respuesta profesional:** se necesita una salida de ejecución reproducible, idealmente ligada al SHA y al entorno. El commit y la documentación acreditan código e instrucciones, no el resultado de la suite.

## Cierre

La rama queda descrita como incorporación de una herramienta de análisis con distintos canales de uso. La documentación del repositorio explica el diseño actual compartido; la evidencia histórica no acredita puertos, resultados de pruebas ni despliegue.

## Términos prácticos para revisar el analizador

- **Normalizar:** dar una forma coherente a los datos antes de procesarlos, como escribir fechas siguiendo una única convención.
- **Fila:** una línea de CSV que representa un registro; la cabecera es la línea que nombra sus columnas.
- **Dato sintético:** dato inventado para probar o demostrar, no información de una persona real.
- **Agregación:** combinar muchos registros en un conteo o promedio, como contar cuántas incidencias hay por estado.
- **Salida:** el resultado que produce una herramienta; puede ser texto en consola o un archivo.
- **Adaptador:** pieza que conecta una forma de uso con una lógica interna, como un enchufe que permite usar el mismo aparato en tomas distintas.

Los términos aclaran la documentación y no son afirmaciones de actividad operativa adicional.

## Ejemplo conceptual, no resultado ejecutado

Imagina tres filas de un CSV, dos correctas y una con una categoría no reconocida. El parser puede conservar las válidas y contar el tipo de error según las reglas del contrato. La capa de métricas calcula los totales sobre el conjunto aceptado y el exportador puede guardar ese resumen.

Este ejemplo enseña el propósito de las capas, no reproduce una salida real ni afirma que se haya ejecutado el dataset de referencia durante esta tarea. Para no confundir explicación con evidencia, cualquier número de resultado debe venir de una ejecución concreta.

## Relación con el resto del monorepo

Un monorepo es un repositorio que guarda varios paquetes o aplicaciones relacionadas. En este caso, el paquete de análisis y la API están en carpetas distintas, pero pueden reutilizar código del mismo repositorio. Es como tener varias herramientas en un taller y compartir una plantilla común.

La presencia actual de `packages/shared/incidents.py` muestra que el área compartida ha evolucionado. No se atribuye esa pieza a la rama inicial sin revisar su historial: una rama y un árbol actual no son necesariamente la misma instantánea.

## Preguntas de seguimiento para una revisión técnica

- ¿Qué casos límite del CSV deberían añadirse a la suite para cubrir errores simultáneos?
- ¿Cómo se garantiza que una exportación no reemplace por accidente un archivo anterior?
- ¿Qué nivel de detalle conviene exportar para que el resumen sea útil sin exponer registros innecesarios?
- ¿Qué dependencia existe entre la biblioteca compartida y el arranque de la API?

Estas preguntas son propuestas para una conversación futura, no cambios que se afirme haber implementado.
