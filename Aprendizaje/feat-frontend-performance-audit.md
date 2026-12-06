# Auditoría de rendimiento frontend: medir, cambiar y comparar

**Nombre exacto de la rama:** `feat/frontend-performance-audit`

## Resultado final concreto

La rama documenta seis capturas Lighthouse iniciales y seis posteriores, realiza un ajuste de prioridad para la imagen hero del sitio corporativo y extrae un Hook reutilizable para los formularios de contraseña del Tracker. También deja una comparación honesta: en las capturas transcritas, Performance bajó entre 1 y 6 puntos en cinco comparaciones y aumentó 3 puntos en Tracker móvil. No hay base para atribuir esas diferencias a los cambios porque no se conservaron informes detallados ni mediciones repetidas bajo condiciones controladas.

El Hook mejora la organización del código y evita repetir estado y validación; no se propone como optimización de carga. La prioridad de la imagen es un candidato de LCP basado en el marcado, no una mejora de LCP demostrada. Las capturas no muestran LCP, CLS, INP ni TTFB.

## Conceptos desde cero

- **Auditoría:** revisión ordenada que recoge evidencias, igual que una inspección técnica antes de reparar un vehículo.
- **Lighthouse:** herramienta de laboratorio que carga una página en condiciones simuladas y puntúa categorías como Performance, Accessibility, Best Practices y SEO. Una puntuación es un resultado de esa corrida, no una medición universal de todas las visitas.
- **Before/after:** capturas antes y después de cambios. Para comparar con justicia hay que usar las mismas páginas y condiciones; dos capturas aisladas no permiten separar el efecto del cambio de la variación normal.
- **LCP:** momento en que aparece el elemento grande más importante de la vista inicial. Una imagen hero podría ser ese elemento, pero debe confirmarse en el informe o trace.
- **INP:** respuesta observada a interacciones reales; un puntaje de laboratorio o el TBT de Lighthouse no es lo mismo que INP de campo.
- **CLS:** medida de desplazamientos inesperados del contenido mientras carga.
- **TTFB:** tiempo hasta el primer byte de respuesta del servidor.
- **Hook:** función de React que encapsula estado y comportamiento reutilizable. Es parecido a una pequeña pieza de una caja de herramientas; no debe esconder reglas de negocio que son diferentes.
- **Mock/intercepción:** respuesta falsa usada por una prueba para simular una API sin depender del servicio real.
- **Commit:** fotografía versionada de un conjunto acotado de cambios. Separar propósito facilita revisar y revertir.

## Aplicaciones, archivos, servicios y puertos

| Aplicación                          | Código                         | URL de medición                                                  |
| ----------------------------------- | ------------------------------ | ---------------------------------------------------------------- |
| Sitio corporativo estático          | `uis/public/`                  | `http://localhost:3000/`                                         |
| Backoffice estático                 | `uis/backoffice/`              | `http://localhost:3001/`                                         |
| Talent Pipeline Tracker con Next.js | `uis/talent-pipeline-tracker/` | `http://localhost:3002/` mediante Compose; Next directo usa 3003 |

La evidencia de capturas está en `audit/before/` y `audit/after/`. El registro y sus límites están en `AUDIT.md`. El Hook queda en `uis/talent-pipeline-tracker/app/lib/use-password-form.ts`; lo usan `app/reset-password/page.tsx` y `app/account/change-password/page.tsx`.

## El proceso, desde cero

### 1. Establecer una línea base

Primero se identifica qué aplicaciones se van a comparar, qué URL corresponde a cada una y cuáles son las capturas de escritorio y móvil. Las seis capturas iniciales se guardaron en `audit/before/`. Cuando los valores no podían leerse de forma fiable, se pidió transcripción en vez de inventarlos.

Una línea base responde “¿desde dónde empezamos?”. Sin ella, un cambio posterior no tiene referencia. Conviene guardar también reportes Lighthouse, versión del navegador, modo, throttling, estado del backend/API y varias corridas; en esta entrega esos informes/condiciones no quedaron disponibles, así que la comparación es limitada.

### 2. Commit `4521271` — registrar evidencia y límites

`docs(performance): record Lighthouse scores and code evidence` guarda los puntajes iniciales comunicados, hallazgos visibles en código y duplicaciones candidatas. La distinción importante es entre **observación** y **causa**: ver una imagen lazy-loaded permite proponer que podría retrasar el LCP, pero no prueba que esa imagen sea el LCP medido. Ver dependencias externas no demuestra por sí solo que expliquen un puntaje.

Este paso mejora la mantenibilidad del trabajo de auditoría: otro desarrollador puede ver qué se sabe, qué es una hipótesis y qué medición falta, en lugar de recibir una conclusión exagerada.

### 3. Commit `63ff2fe` — priorizar la imagen hero

`perf(corporate): prioritize hero image loading` cambia el `img` hero en `uis/public/index.html` de `loading="lazy"` a `loading="eager"` y añade `fetchpriority="high"`.

La lógica: una imagen esencial que aparece en la primera pantalla no debería esperar a que el navegador detecte que se desplazó hacia ella; indicar prioridad permite al navegador considerarla pronto. Sin embargo, prioridad alta compite con otros recursos, y solo es acertada si esa imagen realmente es crítica. No se añadió un preload especulativo porque no había trace que demostrara descubrimiento tardío.

El cambio no se presenta como mejora probada. Los puntajes after del sitio corporativo fueron menores que before: escritorio 94→92 y móvil 79→73. Como faltan repeticiones y datos LCP, no es posible afirmar que el cambio causó la bajada ni que haya ayudado. El siguiente paso correcto sería ejecutar varias mediciones con la misma configuración y revisar el LCP real y la carga de red.

### 4. Commit `d17e444` — extraer estado compartido de contraseña

`refactor(tracker): share password form state hook` crea `usePasswordForm` para compartir valores de contraseña/confirmación, estado busy/error, comprobación de coincidencia y ciclo de envío asíncrono.

La separación reduce duplicación: si cambia cómo se valida la confirmación o cómo se libera el estado busy, hay una sola implementación común. A la vez, cada pantalla mantiene lo que no es común:

- Restablecimiento verifica que exista token, usa la llamada pública y decide su redirección.
- Cambio autenticado conserva la contraseña actual, usa `protectedApiFetch` y presenta su aviso de éxito.

Esto mejora legibilidad y reduce riesgo de que dos formularios diverjan accidentalmente. No hace que la página cargue necesariamente más rápido: no se debe confundir mantenibilidad con Core Web Vitals.

### 5. Cierre de capturas y pruebas

Los seis artefactos posteriores se guardaron en `audit/after/`; `AUDIT.md` registra el score de cada categoría y el delta. Build de producción de Next pasó y Jest pasó con 3 suites / 13 pruebas.

La suite Playwright requiere cautela. El último log completo aportado registra cinco fallos y treinta aprobados, aunque el resumen inicial de la corrida se había indicado como tres fallos y treinta y dos aprobados. Los tres fallos analizados corresponden a login, registro y guard; otras dos pruebas de esa salida completa fallaron en perfil y backoffice. No se debe mezclar esos recuentos como si fueran una única ejecución estable.

El Hook no es causa de los tres fallos de auth: login, registro y guard no lo importan; solo lo usan las páginas de reset/cambio. Para login/registro se encontró una incompatibilidad verificable entre mocks y URL: las pruebas interceptan `https://trackflow-api.test/...`, pero la app usa rutas same-origin `/api/...` y Next las reescribe al API. Así las respuestas simuladas no necesariamente son las consumidas: login permanece sin la respuesta esperada y registro puede obtener otro JWT del backend. Es un problema de aislamiento/configuración del test, no evidencia de que una sesión residual sea la causa.

El guard redirigió a `/login` sin `next` en la traza. El código local mostrado construye el parámetro con pathname y search, pero la evidencia disponible no permite explicar por qué se perdió en la corrida. No se debe adivinar una causa ni cambiar el guard a ciegas. La verificación correcta es repetir el test aislado con servidor de pruebas limpio, sin reutilización de servidor, `localStorage` vacío y comprobar la URL tras la navegación.

Una forma de alinear las intercepciones con el contrato same-origin sería:

```ts
await page.route("**/api/auth/login", async (route) => {
  await route.fulfill({
    json: { access_token: testToken, token_type: "bearer" },
  });
});
await page.route("**/api/users", async (route) => {
  await route.fulfill({ status: 201, json: { id: "user-1" } });
});
```

Este fragmento ilustra el cambio de URL del mock; antes de modificar la suite hay que confirmar si el proxy de test debe interceptarse antes o después de reescrituras y luego ejecutar los tests focalizados. El test de guard debe seguir comprobando el caso sin sesión; sembrar un token allí invalidaría el objetivo.

## Tabla comparativa de Performance

| Aplicación  | Dispositivo | Before | After | Delta |
| ----------- | ----------- | -----: | ----: | ----: |
| Corporativo | Desktop     |     94 |    92 |    −2 |
| Corporativo | Mobile      |     79 |    73 |    −6 |
| Backoffice  | Desktop     |     98 |    97 |    −1 |
| Backoffice  | Mobile      |     90 |    89 |    −1 |
| Tracker     | Desktop     |     94 |    94 |     0 |
| Tracker     | Mobile      |     94 |    97 |    +3 |

Accessibility, Best Practices y SEO no cambiaron en los puntajes comunicados. Las capturas no muestran LCP, INP, CLS ni TTFB, por lo que no se afirma mejora o empeoramiento de Core Web Vitals.

## Por qué Lighthouse cambia entre corridas

Lighthouse es como cronometrar un recorrido en una ciudad: incluso con el mismo coche, el tráfico y el semáforo cambian. En el laboratorio influyen la CPU y carga del host, tareas de fondo, estado de navegador y caché, red y throttling, latencia de servicios/terceros, respuestas del API, contenido cargado, y pequeñas diferencias de versión/configuración. Además, Performance combina varias métricas en una puntuación; un cambio pequeño en tiempos puede mover puntos.

Por eso una corrida after menor no demuestra que el código empeoró y una corrida mayor tampoco demuestra que mejoró. La práctica sólida es:

1. Mantener URL, build de producción, navegador, modo, dispositivo simulado, red/throttling y estado de servicios iguales.
2. Ejecutar varias muestras por escenario y comparar mediana y dispersión, no escoger la mejor.
3. Guardar reporte JSON/HTML y revisar auditorías, trazas, LCP element y waterfall.
4. Separar resultados de laboratorio de datos de campo (CrUX/RUM). TBT es una señal de laboratorio relacionada con trabajo bloqueante, no es INP.
5. Registrar cambios no relacionados y estado de caché/backend para que la comparación sea interpretable.

## Decisiones y límites

- Las observaciones de HTML y código sirven para crear hipótesis priorizadas; no sustituyen trace o medición.
- El ajuste del hero es una decisión razonable solo bajo la hipótesis de que está visible/crítico; su impacto queda sin confirmar.
- El Hook se justifica por duplicación y mantenibilidad, sin reclamar ganancia de velocidad.
- No se afirma que cambió LCP/CLS/INP/TTFB: esos valores no son visibles.
- No se atribuye la puntuación SEO a una etiqueta concreta sin ver las auditorías detalladas.
- No se modificó la lógica de autenticación para esconder o sortear los fallos de Playwright.
- No se exponen tokens, credenciales, contraseñas ni contenido de archivos de entorno.

## Diagrama y lectura

```text
URLs de las tres aplicaciones
              |
              v
    Capturas Lighthouse before
              |
       inspección prudente
         /             \
        v               v
prioridad hero      Hook de formulario
   (hipótesis LCP)   (mantenibilidad)
         \             /
          v           v
      build + pruebas + capturas after
                    |
                    v
       comparación con límites explícitos
```

El diagrama representa el proceso de trabajo, no un pipeline automatizado. La rama compartió dos tipos de cambio distintos: uno busca prioridad de recurso y otro reduce duplicación. La comparación after no prueba causalidad de ninguno de los dos.

## Evidencia y commits

- `4521271` — documentación de puntuaciones iniciales e hipótesis con evidencia de código.
- `63ff2fe` — prioridad eager/high para la imagen hero corporativa.
- `d17e444` — extracción de `usePasswordForm`.
- `1a5a6e0` — tabla after y seis capturas posteriores, en commit separado.
- Verificación registrada: Next build correcto, Jest 3/3 suites y 13/13 tests; Playwright con discrepancia de reportes y fallos descritos arriba.

## Aprendizajes prácticos

- Primero medir y guardar la referencia; después formular hipótesis verificables.
- No confundir correlación temporal con causalidad.
- Dar prioridad a una imagen crítica puede ayudar al LCP, pero dar prioridad a un recurso equivocado puede competir por ancho de banda.
- Extraer un Hook con un límite pequeño mejora mantenimiento; abstraer reglas de negocio distintas puede ocultar diferencias y causar errores.
- Un mock debe interceptar el endpoint que el navegador realmente solicita, incluido un proxy same-origin.
- La prueba que pasa solo confirma su escenario bajo esa configuración; build correcto no reemplaza pruebas de navegador.
- Conservar capturas y valores faltantes es más útil que completar huecos con estimaciones.
- Repetir mediciones ayuda a distinguir una tendencia del ruido de una corrida.

## Preguntas de entrevista

**¿Por qué no afirmar que la imagen hero mejoró LCP?**

**Respuesta sencilla**
Porque no tenemos el valor de LCP ni varias mediciones comparables; solo sabemos que se cambió la prioridad y vemos puntuaciones de laboratorio distintas.

**Respuesta profesional**
El cambio eleva la prioridad de descarga de un recurso que podría ser LCP, pero no hay trace que confirme el elemento ni mediciones repetidas controladas. Los scores agregados before/after no bastan para una atribución causal.

**¿Qué aporta `usePasswordForm`?**

**Respuesta sencilla**
Evita copiar el mismo estado y validación entre dos formularios de contraseña.

**Respuesta profesional**
Encapsula estado y ciclo común de submit manteniendo en cada página token, autorización, endpoint y efectos de negocio. El beneficio es mantenibilidad, no una mejora de rendimiento medida.

**¿Por qué puede variar Lighthouse?**

**Respuesta sencilla**
Porque el navegador, la red y el servidor no están exactamente igual cada vez.

**Respuesta profesional**
La puntuación de laboratorio depende de condiciones y métricas de carga simuladas, actividad del host, caché, red, servicios y versión/configuración. Se necesitan varias muestras equivalentes, mediana, dispersión y reportes detallados para evaluar una tendencia.

**¿Qué revela el fallo del test de login?**

**Respuesta sencilla**
Que el test quizá está vigilando una URL distinta de la que llama la aplicación.

**Respuesta profesional**
El frontend hace fetch a un endpoint same-origin `/api/...` y una reescritura de Next lo proxyfica; el mock registrado para otro origen no coincide. Alinear el mock con la solicitud real restaura aislamiento, sin alterar el flujo funcional de producción.

## Resumen de cierre del proyecto

La rama `feat/frontend-performance-audit` queda documentada con una auditoría inicial, cambios de código separados por propósito, capturas before/after, una comparación explícita y una guía de aprendizaje. La evidencia de rendimiento es limitada a seis pares de capturas con valores transcritos; no se obtuvieron informes Lighthouse detallados ni varias corridas controladas. Por ello el cierre no declara una mejora general de rendimiento ni atribuye causalidad a un cambio.

### Resultado por entregable

- **Auditoría:** `AUDIT.md` recoge aplicaciones, URLs/puertos, hipótesis de código, pruebas y límites de evidencia.
- **Informe:** `REPORT.md` presenta las correcciones y la tabla de Performance, Accessibility, Best Practices y SEO para los tres puertos en escritorio/móvil.
- **Capturas:** `audit/before/` y `audit/after/` conservan seis PNG por etapa para las mismas vistas.
- **Cambio corporativo (`63ff2fe`):** la imagen hero pasa a `loading="eager"` y `fetchpriority="high"`. Es una decisión de prioridad que habría que confirmar con el elemento LCP y una traza; no se midió una mejora atribuible.
- **Cambio Tracker (`d17e444`):** `usePasswordForm` centraliza estado y envío común de reset/cambio. Reduce duplicación y busca mejorar mantenibilidad; no es una optimización de Core Web Vitals.
- **Guía de aprendizaje:** este documento explica el proceso, los conceptos, las decisiones, las pruebas y lo que queda sin demostrar.

### Puntuaciones registradas

| Aplicación               | Escritorio |      Móvil | Lectura prudente                                                |
| ------------------------ | ---------: | ---------: | --------------------------------------------------------------- |
| Corporativo, puerto 3000 | 94→92 (−2) | 79→73 (−6) | Descenso en esta comparación; causa no aislada.                 |
| Backoffice, puerto 3001  | 98→97 (−1) | 90→89 (−1) | Variación pequeña; no prueba regresión de código.               |
| Tracker, puerto 3002     |  94→94 (0) | 94→97 (+3) | Aumento puntual en móvil; no demuestra tendencia ni causalidad. |

Accessibility, Best Practices y SEO no variaron en los valores comunicados. LCP, CLS, INP y TTFB no están visibles; no se informa TBT. Las mediciones no deben convertirse en una afirmación de mejora de Core Web Vitals.

### Verificación y pendientes honestos

- **Build y unit tests:** el build de producción del Tracker pasó; Jest pasó con 3 suites y 13 tests.
- **Playwright:** los resultados disponibles no son uniformes: hubo un resumen de 32/35 y un log completo de 30 aprobados/5 fallidos. Se documentaron fallos en login, registro y guard, además de perfil y smoke de backoffice en el log completo. El desacuerdo de mocks en login/registro se relaciona con URLs distintas de las solicitadas por el frontend. La pérdida de `next` en el guard no tiene causa confirmada. No se alteró auth para ocultar los fallos.
- **Lighthouse:** el intento de ejecución independiente en este Codespace no arrancó por la ausencia de `libcups.so.2` requerida por Chromium. El análisis de scores utiliza las capturas y transcripciones disponibles.
- **Siguiente paso si se necesita concluir impacto:** repetir las seis vistas con build y configuración equivalentes, navegador y throttling fijos, estado de API conocido, varias corridas y reportes JSON/HTML; comparar mediana y revisar LCP element, waterfall y auditorías. Para experiencia real, consultar datos CrUX/RUM cuando existan.
- **Siguiente paso funcional:** corregir las rutas de interceptación de login/registro en los tests y reproducir el guard aisladamente con servidor limpio y almacenamiento vacío, manteniendo válida la prueba de usuario sin sesión.

### Commits de cierre de la rama

| Commit    | Entrega                                                      |
| --------- | ------------------------------------------------------------ |
| `f4e7f7e` | Capturar la línea base Lighthouse.                           |
| `4521271` | Registrar puntuaciones iniciales y evidencia de código.      |
| `63ff2fe` | Priorizar la imagen hero corporativa.                        |
| `d17e444` | Extraer el Hook compartido de formularios de contraseña.     |
| `1a5a6e0` | Documentar comparación after e incluir capturas posteriores. |
| `30f8b4d` | Añadir esta guía didáctica del proceso de auditoría.         |
| `999effe` | Añadir el informe `REPORT.md`.                               |

El resultado final es una entrega trazable y revisable, no una certificación de mejora de rendimiento. La conclusión más sólida es el valor de separar cambios y documentar evidencia, hipótesis, pruebas y límites sin sobreinterpretar una corrida aislada.
