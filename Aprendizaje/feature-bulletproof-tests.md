# Pruebas adicionales de regresión

**Nombre de la rama:** `feature/bulletproof-tests`

## Resultado final concreto

El commit `e4f4605` añadió pruebas unitarias relacionadas con AUTH-088, API-042 y FE-019, así como el plan `TESTING.md` y dependencias/configuración de prueba. Una prueba unitaria comprueba una pieza delimitada, como un botón o una regla, sin recorrer necesariamente toda la aplicación; es parecido a revisar una cerradura por separado antes de probar la casa entera.

La intención es dejar ejemplos ejecutables de comportamientos relevantes. Cuando alguien cambia código más adelante, estas comprobaciones pueden señalar si una expectativa anterior se ha alterado. La existencia de una prueba no significa automáticamente que cubra todos los casos ni que haya sido ejecutada en cada revisión.

## Vocabulario explicado

- **Regresión:** un fallo nuevo que aparece después de un cambio y afecta algo que antes funcionaba.
- **Prueba unitaria:** comprobación pequeña de una función o comportamiento aislado.
- **Fixture:** datos preparados para una prueba; como disponer la mesa antes de ensayar una receta.
- **Cobertura:** medida de qué partes del código fueron recorridas por pruebas, no garantía de ausencia de errores.
- **E2E (extremo a extremo):** recorrido que atraviesa más partes integradas, como seguir un trámite desde la pantalla hasta la respuesta.
- **Contrato de prueba:** comportamiento observable que el test espera; comparable con una regla acordada.

## Piezas, archivos, servicios y puertos

El historial del commit registra los siguientes grupos:

- `services/api/tests/test_auth.py`: pruebas del grupo de autenticación AUTH-088.
- `services/api/tests/test_incident_manager_api.py`: pruebas del grupo API-042 referido a incidencias.
- `services/api/tests/test_records.py`: pruebas relacionadas con registros.
- `services/api/tests/test_suppliers.py`: pruebas relacionadas con proveedores.
- `uis/talent-pipeline-tracker/__tests__/auth.test.ts`: pruebas del cliente de autenticación FE-019.
- `uis/talent-pipeline-tracker/__tests__/candidate-duplicates.test.ts`: pruebas de detección de duplicados.
- `uis/talent-pipeline-tracker/__tests__/phones.test.ts`: pruebas de utilidades telefónicas.
- `uis/talent-pipeline-tracker/jest.config.ts`: configuración Jest mencionada en el commit.
- `TESTING.md`: explica objetivos, escenarios y comandos asociados al plan.
- `pyproject.toml`, `package.json` y archivos de bloqueo registran cambios de dependencias/configuración.

Jest es un ejecutor de pruebas JavaScript/TypeScript: organiza y ejecuta comprobaciones del lado de interfaz. Pytest cumple un papel equivalente en Python. El historial muestra ambos ecosistemas, no un único ejecutor universal.

**Servicios y puertos:** esta contribución añade pruebas y configuración, no documenta un servicio nuevo ni un puerto de red.

## Diagrama y lectura paso a paso

```text
 [Cambio futuro en el código]
            |
            v
 [Ejecutor de pruebas apropiado]
       /                    \\
 [Pytest / API]       [Jest / tracker]
       |                    |
       v                    v
 [Expectativas API]    [Expectativas frontend]
       \                    /
        v                  v
      [Resultado de cada caso]
               |
               v
 [Aviso si se aparta del comportamiento esperado]
```

Lectura cuidadosa: primero se modifica código. Después, cada conjunto se ejecuta con su herramienta correspondiente; pytest se utiliza en el entorno Python y Jest en el proyecto del tracker. Cada test compara un resultado con una expectativa concreta. Una diferencia genera un aviso que ayuda a investigar, pero no localiza por sí sola toda la causa. El diagrama no afirma que todos los grupos se ejecutaran en esta sesión documental.

## Qué aporta cada grupo

AUTH-088 reúne escenarios de autenticación y perfiles, según el plan de pruebas. Es importante porque los errores de acceso pueden afectar privacidad y disponibilidad; una prueba permite repetir el mismo caso sin depender de hacerlo manualmente cada vez.

API-042 abarca endpoints operativos citados en `TESTING.md`, incluidos registros, proveedores e incidencias. Endpoint significa una dirección concreta de la API que recibe una operación, como una ventanilla especializada.

FE-019 comprueba utilidades del frontend relacionadas con sesión, duplicados y teléfonos. La nota del plan identifica `apiUrl`, `protectedApiFetch`, `hasDuplicateEmail`, `internationalPhone` y `getPhoneFields` como temas cubiertos. Esto describe el plan documentado, no permite inferir cobertura exhaustiva.

## Decisiones y fuera de alcance

- Se añadieron pruebas enfocadas a tres grupos de trabajo en vez de presentar una suite única que supuestamente cubre todo.
- `TESTING.md` acompaña a los tests para explicar cómo entenderlos y ejecutarlos.
- El commit añade herramientas de prueba; no cambia por sí mismo el comportamiento de producción.
- No se concluye que todos los errores de autenticación, API o interfaz estén cubiertos.
- No se afirma despliegue, prueba en producción ni incorporación de puertos.
- No se reproducen secretos ni valores de configuración sensibles.
- No se atribuyen resultados de pruebas al acto de redactar esta nota.

## Evidencia y límites

La evidencia primaria examinada es el commit `e4f4605`, cuyo resumen identifica los tres grupos y cuyos archivos cambiados muestran pruebas, documentación y configuración. `TESTING.md` desarrolla el alcance de casos y comandos. La existencia de esos artefactos es verificable en el historial.

El plan `TESTING.md` contiene reportes de ejecución en su texto, pero este documento no vuelve a ejecutar las suites. Los números de resultados pertenecen al reporte consignado en ese plan y no se presentan como validación realizada ahora. Tampoco se infiere que la rama original siga siendo el estado exacto del árbol actual.

## Cómo se comprueba y qué significa

Para comprobarlo en el entorno adecuado, se seguirían los comandos y requisitos indicados en `TESTING.md`. Ejecutar una suite y obtener éxito significa que los casos contenidos en esa suite terminaron según sus expectativas en ese entorno; no demuestra ausencia total de defectos.

Al revisar un resultado conviene separar: qué suite se ejecutó, qué casos contiene, qué dependencias estaban instaladas y qué errores o avisos aparecieron. Un porcentaje de cobertura tampoco indica por sí mismo la calidad de las expectativas.

## Aprendizajes concretos

- Dividir tests por área ayuda a encontrar con rapidez qué responsabilidad falló.
- El nombre del ticket orienta, pero el archivo y el caso concreto explican mejor el alcance real.
- Probar tanto respuestas correctas como entradas incorrectas hace más útil una suite.
- La documentación ejecutable evita que un test quede como pieza que nadie sabe correr.
- Una prueba protege una expectativa concreta, no certifica toda la aplicación.
- Reportar resultados con fecha y contexto evita confundir evidencia histórica con una ejecución reciente.

## Preguntas de entrevista

**¿Qué es una prueba de regresión?**

**Respuesta sencilla:** es repetir una comprobación conocida después de cambiar el programa, para ver si se estropeó algo que funcionaba.

**Respuesta profesional:** automatiza una expectativa observable y la vuelve a ejecutar tras cambios para detectar alteraciones no deseadas en comportamiento previo.

**¿Qué diferencia hay entre una prueba unitaria y una E2E?**

**Respuesta sencilla:** la unitaria mira una pieza pequeña; la E2E sigue un recorrido más largo entre varias piezas.

**Respuesta profesional:** una prueba unitaria aísla una unidad de comportamiento, mientras una E2E valida un flujo integrado a través de componentes y dependencias según el entorno configurado.

**¿La cobertura alta demuestra que no hay errores?**

**Respuesta sencilla:** no; demuestra que se recorrieron partes del código, pero una prueba puede comprobar mal una regla.

**Respuesta profesional:** cobertura mide ejecución de código, no suficiencia ni corrección de aserciones; debe interpretarse junto con escenarios, límites y calidad de los resultados esperados.

**¿Qué deja como evidencia este cambio?**

**Respuesta sencilla:** deja pruebas y una guía para saber qué se quería comprobar.

**Respuesta profesional:** el commit `e4f4605` incorpora tests por grupos funcionales, configuración y `TESTING.md`; no afirmo una nueva ejecución en esta revisión documental.

## Cierre

La rama `feature/bulletproof-tests` fortaleció la capacidad de repetir verificaciones concretas para AUTH-088, API-042 y FE-019. El resultado comprobable aquí es la incorporación documental y de pruebas, no un despliegue ni una garantía universal de calidad.

## Cómo leer una prueba sin sobreinterpretarla

Una prueba suele preparar entradas, ejecutar una acción y comparar la salida con un resultado esperado. Es similar a comprobar una balanza con un peso conocido: que acierte ese peso no demuestra que mida perfectamente todos los objetos, pero sí aporta una comprobación repetible.

En los grupos de esta rama hay distintas fronteras. Las pruebas Python ejercitan la API desde el entorno de pruebas; las pruebas Jest se enfocan en utilidades del tracker. Esa separación es útil porque un fallo de una función de teléfono no se mezcla con un fallo de autenticación de servidor. También significa que un resultado de un grupo no permite inferir el estado del otro.

Las pruebas pueden ser especialmente útiles para reglas que suelen olvidarse: límites, errores de red o entradas inválidas. El plan menciona esos tipos de escenarios en sus grupos, pero cada regla debe relacionarse con su prueba concreta antes de asegurar que está protegida.

### Preparación y aislamiento

Un test fiable procura que sus datos no dependan accidentalmente de otra ejecución. El plan de `TESTING.md` explica fixtures y entornos asociados a las suites. Un fixture es una preparación repetible; un aislamiento adecuado evita que una prueba herede datos dejados por otra.

Las dependencias de prueba son herramientas para desarrollar, no necesariamente componentes que atiendan peticiones de usuarios. Por eso incorporar Jest o pytest-cov no implica añadir servicios a producción ni puertos nuevos.

### Lectura responsable de un fallo

Si un test falla, primero conviene identificar la suite, el caso y la expectativa que se comparó. Después se revisa si falló el comportamiento, la preparación o el entorno. El mensaje de fallo orienta, pero no prueba por sí solo cuál es la causa raíz.

Una suite verde también requiere contexto: commit, dependencias, plataforma y comando. Registrar ese contexto evita comparar resultados incompatibles o presentar como actual un resultado histórico.

### Trazabilidad de la evidencia

El commit `e4f4605` permite relacionar los archivos nuevos con el propósito de la rama. `TESTING.md` es una guía complementaria para entender los grupos. La evidencia se fortalece al vincular una afirmación con ambos: el código que establece la prueba y la documentación que explica por qué existe.

Esta nota no copia datos de configuración ni valores privados. Para reproducir pruebas que requieran servicios o credenciales, se deben seguir los procedimientos autorizados del repositorio y evitar imprimir secretos en terminal o logs.
