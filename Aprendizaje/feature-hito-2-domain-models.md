# Modelos y utilidades de dominio (Hito 2)

**Nombre de la rama:** `feature/hito-2-domain-models`

## Resultado final concreto

La rama agrupa modelos TypeScript y utilidades de dominio para validar, ordenar en colecciones, buscar y transformar datos. También incorpora búsqueda binaria y un chequeo de tipos. Un modelo es como una ficha que dice qué datos debe tener una cosa; por ejemplo, una ficha de producto con identificador y nombre.

El propósito de una librería compartida es que varias partes puedan apoyarse en reglas comunes en vez de reescribirlas por separado. La evidencia del historial incluye implementación de módulos y una comprobación de tipos; no basta para afirmar que toda aplicación consumidora ya los utilizara.

## Vocabulario con ejemplos cotidianos

- **Dominio:** el tema que el programa representa, como productos o personas candidatas; es el vocabulario del negocio.
- **TypeScript:** JavaScript con información de tipos que puede advertir ciertas incompatibilidades antes de ejecutar.
- **Modelo:** descripción de la forma de un dato, parecida a una ficha con campos previstos.
- **Validación:** revisión de que un dato cumple una regla; como comprobar que una fecha existe antes de anotarla.
- **Colección:** grupo de elementos que se trata en conjunto, como una lista de compras.
- **Transformación:** cambiar la forma de un dato conservando el propósito, como ordenar una lista para presentarla.
- **Búsqueda binaria:** método rápido para encontrar un elemento en una lista ordenada, reduciendo a la mitad la zona examinada en cada paso.
- **Chequeo de tipos:** revisión estática que busca incompatibilidades sin ejecutar necesariamente toda la aplicación.

## Piezas, archivos, servicios y puertos

La nota existente y el historial de la rama identifican `packages/shared/` y los módulos siguientes:

- `models.ts`: modelos de los datos del dominio.
- `validations.ts`: utilidades de validación.
- `collections.ts`: operaciones relacionadas con colecciones.
- `search.ts`: búsqueda; el historial también contiene commits explícitos para su implementación y búsqueda binaria.
- `transformations.ts`: operaciones de transformación.
- Configuración TypeScript y script de chequeo de tipos, descritos en la nota de la rama.

La evidencia actual del repositorio también contiene `src/utils/search.ts`, con búsqueda binaria documentada para productos ordenados por SKU ascendente. Esa ubicación pertenece al estado actual y no debe confundirse automáticamente con la estructura original de Hito 2. Por eso esta nota conserva `packages/shared/` como referencia histórica comunicada por la nota y trata los archivos actuales como corroboración parcial, no como prueba de que todos los módulos sigan exactamente allí.

**Servicios y puertos:** estos módulos son utilidades de código y no un servicio de red. No se identifican puertos.

## Diagrama y lectura paso a paso

```text
 [Dato que una parte del programa quiere usar]
                     |
                     v
        [Modelo describe su forma esperada]
                     |
                     v
           [Validación revisa reglas]
                     |
                     v
        [Dato preparado para la operación]
            /          |            \\
           v           v             v
 [Colección]      [Búsqueda]   [Transformación]
           \           |            /
            v          v           v
           [Resultado utilizado por otra pieza]
```

Lectura paso a paso: una pieza recibe un dato. El modelo explica qué forma se espera, y la validación puede revisar reglas antes de continuar. Según la necesidad, otra función recorre una colección, busca un elemento o transforma su representación. El resultado vuelve a quien lo solicitó. Las flechas muestran una relación conceptual, no una secuencia obligatoria ni una dependencia técnica demostrada entre todos los módulos.

## Búsqueda binaria explicada con cuidado

Imagina una guía telefónica ordenada alfabéticamente. En vez de empezar por la primera página, se abre por el centro y se decide si el nombre buscado está antes o después. Se repite sobre la mitad adecuada. Esa es la idea de búsqueda binaria.

La condición importante es que la lista esté ordenada según el mismo criterio que usa la búsqueda. Si se aplica a una lista desordenada, el resultado puede ser incorrecto. El historial de commits confirma que se añadió esta capacidad; la evidencia actual de `src/utils/search.ts` indica orden por SKU ascendente para los productos en esa implementación actual.

## Decisiones y fuera de alcance

- Se separan utilidades por propósito —modelos, validación, colecciones, búsqueda y transformaciones— para que cada pieza tenga una responsabilidad reconocible.
- La búsqueda binaria aprovecha una lista ordenada; no se presenta como reemplazo universal de cualquier búsqueda.
- El chequeo de tipos sirve como barrera temprana contra algunas incompatibilidades, pero no valida reglas de negocio en tiempo de ejecución por sí solo.
- No se afirma que los modelos cubran todos los datos del producto ni que todos los consumidores estén migrados.
- No se especifican interfaces o tipos concretos no corroborados en la fuente consultada.
- No se atribuyen pruebas ejecutadas ni resultados de despliegue a la nota.
- No hay API, servidor o puerto que añadir a esta descripción.

## Evidencia y límites

El historial Git disponible confirma commits de implementación para `search.ts` y adición de búsqueda binaria (`9f6be64` y `6554e36`). La nota ya existente de Hito 2 enumera los otros módulos y el chequeo de tipos. El repositorio actual conserva una búsqueda binaria en `src/utils/search.ts`, pero no se ha demostrado aquí que esa ruta sea idéntica a la estructura original de la rama.

No se inspecciona ni reconstruye en esta nota el contenido completo de cada commit histórico. Por ello las descripciones funcionales siguen al nivel que permiten los nombres, títulos de commits y notas existentes, sin inventar firmas, reglas, valores límite o cobertura.

## Cómo se comprueba y qué significa

El historial señala un script de chequeo de tipos. Ejecutarlo en el proyecto y configuración correspondientes permitiría comprobar que los tipos actuales son coherentes según el compilador. Un chequeo satisfactorio no demostraría que todas las funciones produzcan la respuesta funcional deseada para cualquier entrada.

Para búsqueda binaria, una comprobación sensata incluiría un elemento presente, uno ausente y una lista ordenada; también conviene reconocer la precondición de orden. Esta nota no afirma que esos casos se hayan ejecutado durante la documentación.

## Aprendizajes concretos

- Compartir una regla puede evitar que distintas pantallas interpreten el mismo dato de maneras incompatibles.
- Los tipos hacen visibles algunas expectativas, pero no reemplazan las pruebas funcionales.
- Un algoritmo rápido puede requerir una condición previa; en búsqueda binaria, el orden es esencial.
- Mantener módulos pequeños ayuda a explicar su responsabilidad y a aislar cambios.
- Las rutas actuales y las históricas pueden diferir; la documentación debe decir qué evidencia corresponde a cada época.
- Un chequeo estático y una prueba en ejecución responden preguntas distintas.

## Preguntas de entrevista

**¿Qué aporta TypeScript frente a JavaScript sin tipos?**

**Respuesta sencilla:** ayuda a detectar algunas mezclas equivocadas antes de poner el programa en marcha.

**Respuesta profesional:** añade análisis estático basado en tipos que puede detectar incompatibilidades durante el desarrollo; no sustituye validación en ejecución ni pruebas de comportamiento.

**¿Cómo funciona la búsqueda binaria y qué necesita?**

**Respuesta sencilla:** mira el centro de una lista ordenada y descarta la mitad donde no puede estar lo buscado.

**Respuesta profesional:** compara con el elemento medio y reduce iterativamente el intervalo de búsqueda; requiere una colección ordenada con el mismo criterio de comparación.

**¿Qué diferencia hay entre validar un tipo y validar un dato real?**

**Respuesta sencilla:** el tipo revisa la forma que el programa espera; la validación revisa si el valor recibido cumple una regla.

**Respuesta profesional:** el análisis estático verifica compatibilidad en el código, mientras la validación en ejecución debe comprobar entradas concretas que pueden venir de fuera del sistema.

**¿Qué demuestra un typecheck correcto?**

**Respuesta sencilla:** que el compilador no encontró ciertas incompatibilidades, no que todo funcione perfecto.

**Respuesta profesional:** confirma consistencia bajo las reglas y configuración del compilador; no verifica por sí mismo resultados de negocio ni cobertura de escenarios.

## Cierre

Hito 2 registra una base compartida de modelos y utilidades, con búsqueda binaria y chequeo de tipos. El historial respalda la existencia y propósito general de esas piezas; la nota no infiere despliegue, adopción total ni resultados de prueba no verificados.

## Ejemplos de uso conceptual

Si una parte recibe una lista de productos, una colección permite tratarla como conjunto y una búsqueda puede localizar un producto. Si luego hay que mostrarla en otro formato, una transformación puede preparar la representación adecuada. Estos ejemplos explican las categorías de utilidades; no describen funciones o nombres de métodos específicos de la rama.

Una validación puede ser útil cuando los datos vienen de una fuente que no controla el programa. Sin embargo, declarar un tipo TypeScript no convierte automáticamente una cadena recibida por red en un valor válido. El programa necesita comprobar entradas reales en el momento correspondiente.

## Criterios para seleccionar un algoritmo

Elegir búsqueda binaria tiene sentido cuando los elementos están ordenados y la operación de comparación es consistente. Para listas pequeñas o datos sin orden, otro método puede ser más sencillo. La nota no propone una elección universal: el algoritmo debe ajustarse a los datos y a la necesidad real.

La diferencia entre una solución eficiente y una correcta también importa. Reducir pasos no compensa una precondición que no se cumple. Por eso documentar el orden requerido forma parte de explicar el algoritmo, incluso cuando la implementación sea breve.

## Diseño reutilizable y límites

Una biblioteca compartida puede reducir duplicación, pero reutilizar código tiene coste: los consumidores pasan a depender de esa interfaz común. Cambiar una regla compartida puede afectar a más de una pantalla. Tipos claros, nombres consistentes y pruebas en los consumidores ayudan a gestionar ese impacto.

El historial aquí descrito respalda módulos de propósito general, no una arquitectura completa de todos los dominios de Trackflow. La nota evita atribuir dependencias entre módulos sin evidencia directa.

## Trazabilidad temporal

Los commits `9f6be64` y `6554e36` aportan evidencia localizada sobre la búsqueda y su mejora. El estado actual puede haber reorganizado archivos o añadido usos después. Al explicar una rama, se mantiene la diferencia entre lo que se añadió entonces y lo que hoy existe en el repositorio.

Si se desea afirmar el comportamiento exacto de una función, hay que revisar su implementación y sus pruebas correspondientes. Los títulos de commits y los nombres de archivos orientan, pero no sustituyen una lectura detallada del código.

## Nota sobre reutilización

Una utilidad compartida facilita aplicar una regla de la misma manera en varios lugares. Antes de cambiarla, conviene buscar sus consumidores y revisar si el cambio conserva la compatibilidad que esperan. Esta recomendación es una lección general, no una afirmación sobre consumidores específicos de la rama.
