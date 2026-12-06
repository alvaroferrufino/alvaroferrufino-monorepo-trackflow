# Hito 3 — Flujo de seguimiento de talento

**Nombre de la rama:** `feature/hito-3-talent-pipeline-tracker`

> Esta nota distingue la evidencia del historial de la configuración actual del monorepo. No se volvieron a ejecutar las pruebas de la rama al redactarla.

## Resultado final concreto

El trabajo desarrolla una interfaz para seguir candidatos a través de un proceso de selección. Incluye listado y filtros, representación visual de etapas y estados finales, formularios y persistencia local de algunos datos. Persistencia significa conservar información después de cambiar de pantalla o recargar; guardar en el navegador no equivale a sincronizar con un servidor.

El cierre de la rama incluye el commit `b234db1`, cuyo título informa limpieza del código, seguridad de tipos y “100% passing Playwright E2E tests”. Esa es una afirmación registrada en el historial de la rama. No es una ejecución realizada ahora ni significa que el sistema entero esté libre de defectos.

## Términos desde cero

- **Tracker/pipeline:** tablero o proceso para seguir el avance de candidatos; se parece a una carpeta que pasa por distintas mesas de revisión.
- **Etapa:** paso del proceso, como revisión o entrevista.
- **Estado final:** marca que indica que el proceso para una candidatura se ha cerrado.
- **Filtro:** regla que muestra solo parte de una lista, como ver únicamente expedientes pendientes.
- **Parámetro de URL:** dato añadido a la dirección de una página; puede conservar una selección al volver o compartir el enlace.
- **IndexedDB:** almacenamiento integrado en el navegador para datos estructurados; como un cajón local, no una base compartida automáticamente con otros dispositivos.
- **Normalización:** ordenar o convertir datos a una forma coherente, como escribir teléfonos con un formato común.
- **Playwright E2E:** herramienta para automatizar recorridos de interfaz de principio a fin.
- **Seguridad de tipos:** comprobaciones estáticas que detectan algunas incompatibilidades en el código.

## Piezas, archivos, servicios y puertos

- La interfaz del tracker vive actualmente en `uis/talent-pipeline-tracker/`; esta ruta sirve para localizar el proyecto presente, no implica que cada commit histórico tuviera idéntica estructura.
- Los filtros de listado usan parámetros de URL, según las notas de la rama.
- Parte del flujo de formulario persiste en IndexedDB local.
- El commit `b234db1` modifica `README.md`, `playwright.config.ts` y `tests/candidate-forms.spec.ts`, según el historial consultado. Esos archivos concretan la documentación y los escenarios E2E tocados en ese cierre.
- La nota general de la rama también describe normalización de detalles de candidato; no se atribuyen algoritmos o reglas concretas que no estén verificadas aquí.

**Servicios y puertos:** no se identifica un puerto histórico en esta rama. Los puertos de Docker observados en cambios de infraestructura posteriores no se presentan como parte original del Hito 3.

## Diagrama y lectura paso a paso

```text
 [Persona usuaria]
     |
     v
 [Listado de candidatos] <---- [Filtros / dirección URL]
     |
     v
 [Detalle y etapa visible]
     |
     +------> [Formulario de candidato]
             |
             v
          [Almacenamiento local]
           IndexedDB

 [Pruebas Playwright] ---> recorren escenarios de interfaz
```

Lectura paso a paso: la persona abre el listado. Puede aplicar filtros y la dirección puede representar parte de esa selección. Al elegir un candidato llega al detalle y ve su etapa o estado. El formulario permite completar información contemplada por el flujo, y IndexedDB conserva determinados datos dentro del navegador. Por separado, Playwright conduce un navegador de prueba por escenarios automatizados. La flecha no representa sincronización de IndexedDB con la API ni confirma qué dependencias concretas fueron reales o simuladas en cada test.

## Qué significa almacenamiento local

IndexedDB es una base de datos del lado del navegador. A diferencia de una variable en memoria, puede conservar datos estructurados entre recargas, sujeto a políticas, espacio disponible y acciones del navegador o de la persona usuaria.

La diferencia práctica es importante: un dato local no se comparte por sí solo con otro ordenador, cuenta o navegador. Tampoco debe suponerse que existe copia de seguridad en servidor. El alcance descrito es persistencia local de formulario, no sincronización remota demostrada.

## Decisiones y fuera de alcance

- El listado, filtros y presentación de etapas se describen como funciones de interfaz.
- Los filtros en URL ayudan a conservar una vista, pero no implican que la dirección autorice acceso a datos.
- IndexedDB se trata como persistencia en ese navegador, no como fuente central de verdad.
- Las pruebas Playwright recorren escenarios incluidos; un resultado positivo no cubre toda combinación de datos o navegación.
- No se afirma una integración remota concreta para cada campo del formulario.
- No se atribuyen puertos de infraestructura Docker posteriores al historial original del tracker.
- No se afirma despliegue productivo ni modificación de registros reales durante las pruebas.

## Evidencia y límites

El commit `b234db1` es evidencia del cierre documentado: título sobre limpieza, tipos y E2E, y cambios en README, configuración Playwright y pruebas del formulario de candidato. La rama y notas asociadas describen listado, filtros, etapas, formularios y persistencia IndexedDB.

La expresión “100% passing” se conserva como declaración del título del commit. No se ha comprobado aquí qué conjunto exacto de escenarios representaba el 100%, qué versión de navegador se utilizó ni si el mismo resultado se reproduce en el estado actual. Por ello no se convierte en una afirmación de cobertura total del producto.

## Cómo se comprueba y qué significa

Playwright automatiza un navegador para que siga pasos y verifique resultados de interfaz. Para reproducir una comprobación se requiere la configuración y dependencias del proyecto en el momento adecuado. El historial registra el resultado declarado, pero este documento no ejecutó el comando.

Una prueba E2E satisfactoria da confianza en los escenarios automatizados bajo su entorno de prueba. No prueba funciones que no aparecen en ellos, ni todos los navegadores, tamaños de pantalla, datos o errores de red posibles. Una comprobación de tipos, por su parte, responde si el código satisface ciertas reglas estáticas; no sustituye el recorrido del navegador.

## Aprendizajes concretos

- Los filtros en URL pueden hacer reproducible una vista, siempre que no se confundan con permisos.
- Guardar en el navegador y guardar en un servidor son responsabilidades distintas.
- La interfaz debe comunicar etapas de forma comprensible sin que la etiqueta visual se confunda necesariamente con el dato almacenado.
- E2E ayuda a validar un recorrido realista, pero solo dentro del escenario automatizado.
- El resultado de un test debe atribuirse a su commit y contexto, no presentarse como una ejecución reciente sin volver a correrlo.
- Los cambios posteriores de infraestructura no deben retroactivamente atribuirse a una rama anterior.

## Preguntas de entrevista

**¿Qué aporta IndexedDB frente a guardar datos solo en memoria?**

**Respuesta sencilla:** la memoria suele desaparecer al cerrar o recargar; IndexedDB es un cajón del navegador que puede conservar datos.

**Respuesta profesional:** IndexedDB persiste datos estructurados del lado del cliente entre sesiones, sujeto a límites y políticas del navegador; no implica sincronización ni copia remota.

**¿Qué comprueba una prueba E2E?**

**Respuesta sencilla:** comprueba que se pueda completar un recorrido de principio a fin en la interfaz.

**Respuesta profesional:** automatiza un flujo integrado a través de la interfaz y las dependencias incluidas en la configuración; su alcance queda limitado a escenarios, datos y entorno de ejecución.

**¿Por qué poner filtros en la URL?**

**Respuesta sencilla:** así se puede volver a la misma vista o compartir una dirección con esos filtros.

**Respuesta profesional:** serializar filtros en parámetros permite que el estado de navegación sea reproducible y navegable; no debe usarse como mecanismo de autorización.

**¿Qué significa el “100% passing” del commit?**

**Respuesta sencilla:** el historial dice que pasó el conjunto de pruebas usado entonces; no que se haya probado todo el producto ahora.

**Respuesta profesional:** es un resultado reportado en el título del commit `b234db1`; sin contexto adicional sobre suite y ejecución actual, no se interpreta como cobertura integral ni garantía futura.

## Cierre

Hito 3 dejó un flujo de seguimiento con interfaz, filtros, etapas y persistencia local, además de escenarios Playwright reportados como satisfactorios en el commit de cierre. La sincronización remota, los puertos posteriores y una nueva ejecución de pruebas quedan fuera de lo que esta evidencia permite afirmar.

## Pensar el ciclo de vida de un candidato

Un pipeline de selección representa cambios a lo largo del tiempo. Una etapa comunica en qué punto se encuentra el proceso, mientras un estado final indica que ese recorrido ya no sigue activo de la misma forma. La presentación de ambos debe ser entendible para quien revisa el expediente.

La pantalla puede mostrar una etiqueta humana aunque internamente se utilice un valor técnico. Es una práctica habitual de interfaz, pero no se detallan aquí las etiquetas o transiciones exactas de la rama porque la evidencia disponible en esta revisión no las enumera completamente.

## Navegación reproducible

Cuando un filtro se conserva en la URL, volver atrás o compartir la dirección puede restaurar una vista. Eso mejora la navegación y facilita explicar un caso a otra persona. Aun así, la URL no es una autorización: los permisos deben comprobarse por separado en el sistema que protege los datos.

También conviene pensar qué ocurre si un parámetro es inválido o antiguo. La interfaz puede necesitar ignorarlo o mostrar un valor seguro, pero no se atribuye aquí una estrategia concreta sin revisar cada implementación.

## Datos locales y expectativas de usuario

Guardar datos en el navegador puede mejorar la continuidad de un formulario si la página se recarga. También crea límites: el dato queda ligado al navegador y puede borrarse. Una persona puede esperar que su información aparezca en otro dispositivo, por lo que explicar el alcance local evita expectativas falsas.

La persistencia local debe evaluarse según el tipo de dato y la necesidad de negocio. Esta nota registra que se empleó IndexedDB para datos del flujo; no expone ni presupone el contenido exacto de cada registro guardado.

## Interpretar la suite E2E

Las pruebas E2E son más cercanas al uso real que una prueba de una función aislada, pero pueden ser más sensibles al entorno. Una configuración de navegador, tiempos o servicios puede influir en su resultado. La mención de Playwright en el cierre de la rama identifica la tecnología y el resultado declarado, no el detalle de todos esos factores.

Al reproducir una suite, se deberían conservar los comandos y dependencias documentados por el proyecto en la versión que se quiere comprobar. Si el proyecto evolucionó, un resultado nuevo debe anotarse con su propio contexto y no reemplazar silenciosamente el registro histórico.

## Cómo mantener el alcance honesto

La interfaz del tracker y sus pruebas pertenecen a un momento de evolución del monorepo. Los servicios y puertos agregados posteriormente pueden cambiar cómo se ejecuta hoy, sin cambiar qué evidencia tenía el commit histórico. Mantener esa separación permite explicar el trabajo sin adjudicar retrospectivamente componentes que aún no formaban parte de él.

Para ampliar esta documentación con más precisión, haría falta inspeccionar los commits funcionales anteriores a `b234db1`, confirmar la implementación de filtros y almacenamiento, y ejecutar la suite en el entorno deseado. Hasta entonces, esta nota se limita a los hechos apoyados por las notas y el historial consultado.
