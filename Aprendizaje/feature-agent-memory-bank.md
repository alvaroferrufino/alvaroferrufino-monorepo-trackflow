# Contexto compartido y memoria para agentes

**Nombre exacto de la rama:** `feature/agent-memory-bank`

## Resultado final concreto

El commit `ea20f42` añadió y actualizó documentación para que las personas y los agentes que colaboran en TrackFlow compartan una base de contexto. Un agente aquí es un asistente de software que puede leer instrucciones y ayudar con tareas del repositorio. La memoria funciona como un cuaderno de proyecto: conserva propósito, tecnología y progreso para que una sesión nueva no dependa únicamente de recordar una conversación anterior.

El cambio es documental y de gobernanza. Gobernanza significa acordar reglas sobre cómo se trabaja: por ejemplo, dónde viven ciertos documentos y qué convenciones seguir. No es un servicio web, una base de datos ejecutable ni una función visible en una pantalla de usuario.

El commit demuestra qué documentos se guardaron en el historial. No demuestra que cada agente los lea automáticamente, ni que una herramienta concreta los aplique sin configuración. El efecto depende del mecanismo del entorno y de que se consulte el material.

## Conceptos desde cero

- **Contexto:** información que explica qué es el proyecto y por qué existe; como el mapa que recibe alguien nuevo.
- **Gobernanza:** reglas compartidas para tomar decisiones y mantener orden en el trabajo.
- **Memoria persistente:** notas que siguen disponibles después de cerrar una conversación o sesión.
- **Regla de agente:** instrucción que orienta cómo debe trabajar un asistente en ciertos archivos o tareas.
- **Markdown:** texto plano con títulos, listas y enlaces; puede leerse tanto como texto como en formato visual.
- **Historial Git:** registro de versiones, parecido a un cuaderno donde cada cambio queda fechado y atribuible.
- **Commit:** conjunto de cambios guardado en Git con un identificador; no es lo mismo que una prueba ejecutada.
- **Convención:** forma acordada de nombrar o ubicar archivos, para que el equipo encuentre las cosas de manera predecible.

## Documentos y piezas incluidos

El commit añade `.agents/rules/trackflow-monorepo-conventions.md`, una regla dedicada a convenciones del monorepo. Un monorepo es un repositorio que reúne varias aplicaciones o paquetes relacionados.

También añade `.agents/skills/create-trackflow-spec/SKILL.md`. Una skill es una guía reutilizable para una tarea; por el nombre y la ruta, esta se ocupa de crear una especificación TrackFlow. No debe confundirse con un ejecutable o una prueba.

`AGENTS.md` queda añadido como documento general de instrucciones para agentes.

`BRIEFING.md` también se añade como material de orientación del proyecto.

Se modifican `CONTEXT.md` y `CONTEXT.es.md`, para ofrecer contexto en inglés y español.

Se modifican `README.md` y `README.es.md`, las puertas de entrada de la documentación general en ambos idiomas.

En `memory-bank/` se añaden tres notas:

- `projectbrief.md`: sirve como ficha breve del propósito y alcance del proyecto.
- `techContext.md`: organiza información tecnológica y contexto de implementación.
- `progress.md`: registra el progreso y el estado de trabajo documentado.

La lista anterior sale del registro de nombres del commit, no de una afirmación de que todas las reglas estén activas en cada editor.

**Servicios y puertos:** el cambio no crea un proceso servidor ni modifica una puerta de red identificada. Los documentos ayudan a las personas y herramientas; no escuchan solicitudes HTTP.

## Diagrama ASCII y lectura paso a paso

```text
           ┌──────────────────────┐
           │  AGENTS.md / reglas  │
           └──────────┬───────────┘
              │ orientan
    ┌─────────────────┼───────────────────┐
    v                 v                   v
┌───────────────┐ ┌───────────────┐  ┌─────────────────┐
│ CONTEXT /     │ │ memory-bank/  │  │ Skill de spec   │
│ README        │ │ propósito,    │  │ y convenciones  │
│ proyecto      │ │ técnica, avance│  │ .agents/        │
└───────┬───────┘ └───────┬───────┘  └────────┬────────┘
    └─────────────────┼───────────────────┘
              v
         [Persona o agente consulta]
              |
              v
         [Trabajo con contexto común]
```

Cómo leerlo: arriba están las instrucciones generales y específicas. Los documentos de contexto describen el proyecto; la carpeta de memoria organiza información duradera por propósito, tecnología y avance; la skill ofrece una guía para una tarea determinada. Las flechas significan «puede consultar» y no una automatización garantizada. Al final una persona o agente usa lo leído para trabajar con menos suposiciones.

Paso a paso para aplicar el material: primero localizar `AGENTS.md` y las reglas que correspondan a la tarea; después leer el contexto general en el idioma útil; consultar la nota técnica o de progreso si se necesita recuperar decisiones; finalmente seguir la skill específica si la tarea coincide. Antes de modificar un documento, comprobar que esa regla continúa vigente en el repositorio.

## Decisiones y exclusiones

- Se usan documentos distintos para el contexto general, reglas de trabajo, especificaciones guiadas y memoria de proyecto.
- Se mantienen textos en español e inglés para que el contexto principal esté disponible en ambos idiomas.
- El memory bank separa propósito, contexto técnico y progreso en archivos independientes; así una actualización de progreso no obliga a reescribir el propósito.
- Las reglas se guardan bajo `.agents/`, con un archivo general `AGENTS.md` adicional.
- No se afirma que todos los asistentes del mercado reconozcan `.agents/` o `SKILL.md` automáticamente.
- No se documenta una interfaz web, API, base de datos ni puerto porque el commit es documental.
- No se afirma que una regla garantice resultados correctos: solo establece orientación que debe revisarse y aplicarse.
- No se incluyen credenciales ni valores de configuración.
- No se atribuye despliegue, build ni ejecución de pruebas a este cambio documental.

## Cómo se verifica y qué significa la evidencia

La evidencia consultada es el historial Git: `ea20f42` tiene el mensaje de añadir contexto, gobernanza, memory bank y reglas, y el listado de archivos confirma las rutas enumeradas. Esto verifica que los documentos quedaron registrados en ese commit.

No se ejecutó una prueba automática para esta nota. Tampoco se midió si todos los agentes consumen los documentos o si la orientación mejora la calidad de una tarea. El historial acredita el cambio de archivos, no la adopción universal de sus instrucciones.

Una revisión futura podría comprobar que los enlaces y rutas aún existen, leer las reglas actuales y pedir a un colaborador que siga una instrucción concreta. Ese ejercicio demostraría disponibilidad y comprensión en ese contexto, no el comportamiento de cualquier herramienta externa.

## Aprendizajes prácticos

- La memoria del proyecto debe estar en el repositorio si se necesita compartirla y mantenerla junto al código.
- Una nota de progreso puede caducar; distinguir hechos actuales de decisiones históricas evita tratar el pasado como estado presente.
- La ubicación predecible vale tanto como el contenido: una regla que nadie encuentra no orienta el trabajo.
- Las reglas generales y las guías de una tarea concreta cumplen propósitos distintos.
- Un documento en dos idiomas requiere mantener el sentido alineado, no traducir palabras de forma mecánica.
- El historial demuestra que se guardó una instrucción, no que el equipo la siguió ni que el software la aplicó automáticamente.
- Los agentes también necesitan límites: deben diferenciar evidencia del repositorio de inferencias y preguntar cuando falta información.
- El contexto compartido reduce repeticiones, pero no reemplaza revisar los archivos actuales antes de cambiar código.

## Preguntas de entrevista

**¿Para qué sirve un memory bank en un repositorio?**

**Respuesta sencilla**
Es un cuaderno compartido del proyecto: ayuda a la siguiente persona o sesión a saber qué se está construyendo y qué se hizo.

**Respuesta profesional**
Es un conjunto de documentos versionados que conserva contexto, tecnología y progreso. En esta rama se organizó en `projectbrief.md`, `techContext.md` y `progress.md`; esa estructura facilita recuperar información sin depender de una conversación efímera.

**¿Una regla escrita garantiza que el agente la obedezca?**

**Respuesta sencilla**
No. Es como un cartel: ayuda si la persona lo ve y lo sigue, pero no es un candado automático.

**Respuesta profesional**
No por sí sola. El archivo define orientación; el consumo depende del host, de la configuración y del contexto cargado. La verificación debe distinguir la existencia de la regla de su aplicación efectiva.

**¿Por qué separar contexto, memoria y skill?**

**Respuesta sencilla**
Porque el mapa del proyecto, el cuaderno de avance y las instrucciones para una tarea no son lo mismo.

**Respuesta profesional**
La separación reduce mezcla de responsabilidades: el contexto describe el dominio, el memory bank conserva estado entre sesiones y la skill guía un procedimiento reutilizable. Eso permite actualizar cada aspecto con cambios más acotados.

**¿Qué evidencia permite afirmar que el cambio se hizo?**

**Respuesta sencilla**
El commit muestra qué documentos se añadieron o cambiaron, pero no demuestra que todos los usen.

**Respuesta profesional**
`ea20f42` y su lista de archivos respaldan la incorporación de los documentos. No hay en esa evidencia una métrica de adopción ni una ejecución de pruebas, por lo que no afirmaría esos resultados.

## Uso y mantenimiento cotidiano

Al comenzar una tarea nueva, leería el contexto antes de proponer cambios. Después buscaría si hay una regla concreta para la carpeta afectada. Este orden reduce el riesgo de aplicar una convención general cuando existe una instrucción específica.

Para actualizar la memoria, separaría información estable de información temporal. El propósito del sistema cambia menos que el progreso de un sprint; por eso una actualización del día debería ir en el lugar que corresponda, no sobrescribir el objetivo del proyecto.

Una revisión sencilla de mantenimiento puede seguir esta lista:

1. Confirmar que el archivo de memoria sigue existiendo y tiene un contexto comprensible.
2. Comparar afirmaciones técnicas con el estado actual del repositorio.
3. Marcar decisiones históricas como tales, para que no parezcan necesariamente vigentes.
4. Corregir enlaces y rutas que ya no existan.
5. Mantener las versiones española e inglesa coherentes cuando se actualice el contexto.
6. Evitar copiar credenciales o datos personales en documentación persistente.
7. Revisar en Git qué archivos cambiaron antes de guardar la actualización.

La existencia de `memory-bank/progress.md` hace posible ese registro, pero no confirma que cada persona mantenga la nota al día. La calidad de la memoria depende de revisiones pequeñas y frecuentes, no solo de haber creado una carpeta.

También es útil registrar incertidumbres. Es mejor escribir «pendiente de verificar» que completar un hueco con una suposición. Un agente puede proponer una hipótesis, pero debe etiquetarla como hipótesis y buscar evidencia antes de alterar código.
