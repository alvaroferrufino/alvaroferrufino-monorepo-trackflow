# Informe de auditoría de rendimiento frontend

**Rama:** `feat/frontend-performance-audit`
**Fecha de referencia de las capturas:** 2026-12-06
**Estado:** comparativa descriptiva basada en las capturas PNG `audit/before/` y `audit/after/` y en los valores Lighthouse transcritos en `AUDIT.md`.

## Resumen ejecutivo

Se revisaron tres frontends expuestos en los puertos 3000, 3001 y 3002, en escritorio y móvil. Las correcciones de la rama fueron: priorizar la descarga de la imagen hero del sitio corporativo y extraer el Hook `usePasswordForm` para reducir duplicación entre formularios de contraseña del Tracker.

La comparación disponible muestra que Performance subió 3 puntos en Talent Pipeline Tracker móvil (94→97), no cambió en escritorio (94→94) y bajó entre 1 y 6 puntos en las otras cuatro vistas. Esto describe una única corrida/captura después de los cambios en Codespace; no demuestra por sí solo causalidad ni una tendencia real. No se dispone de informes Lighthouse JSON/HTML ni de valores legibles para LCP, CLS, INP, TBT o TTFB. Por tanto, no se puede afirmar una mejora concreta de Core Web Vitals ni asociar el +3 a una corrección específica.

## Alcance y método

| Aplicación                                               | Puerto | Capturas comparadas                                       |
| -------------------------------------------------------- | -----: | --------------------------------------------------------- |
| Sitio corporativo (`uis/public/`)                        |   3000 | `corporate-desktop.png`, `corporate-mobile.png`           |
| Backoffice (`uis/backoffice/`)                           |   3001 | `backoffice-desktop.png`, `backoffice-mobile.png`         |
| Talent Pipeline Tracker (`uis/talent-pipeline-tracker/`) |   3002 | `talent-tracker-desktop.png`, `talent-tracker-mobile.png` |

Cada imagen posterior se compara con la captura previa del mismo nombre y modo. Los nombres y ubicación sirven para rastrear la evidencia: `audit/before/` y `audit/after/`. El intento de lanzar Lighthouse de forma independiente en el entorno quedó bloqueado porque Chromium no pudo arrancar sin `libcups.so.2`; los valores de la tabla son los transcritos de las capturas, no una nueva medición ejecutada para este informe.

La documentación disponible no fija versión de Lighthouse/Chrome, perfil exacto de dispositivo, throttling, estado de caché, carga del host ni estado equivalente del backend/API. Por eso la comparación es orientativa. Las puntuaciones Lighthouse son de laboratorio: no equivalen a datos de campo de usuarios.

## Correcciones aplicadas

### Commit `63ff2fe` — priorizar el recurso hero corporativo

En `uis/public/index.html`, la imagen hero dejó de usar `loading="lazy"` y pasó a `loading="eager"`; además se añadió `fetchpriority="high"`. La intención es que el navegador solicite pronto una imagen visible y potencialmente importante para el Largest Contentful Paint (LCP, el momento en que aparece el mayor elemento visible).

Es una intervención acotada basada en el marcado, pero no se confirmó mediante trace que la imagen fuese el elemento LCP ni se conservaron mediciones LCP antes/después. Tampoco se debe interpretar el cambio como una mejora medida: Performance corporativo bajó en las capturas posteriores, y una corrida aislada no permite atribuir esa diferencia al cambio.

### Commit `d17e444` — compartir lógica de formularios de contraseña

Se extrajo `usePasswordForm` en `uis/talent-pipeline-tracker/app/lib/use-password-form.ts` para compartir estado de contraseña y confirmación, estado de envío/error, comprobación de coincidencia y ciclo asíncrono de envío.

Las páginas conservan sus reglas particulares: restablecer contraseña valida el token y realiza la llamada pública; cambiar contraseña requiere el contexto autenticado y mantiene su manejo de contraseña actual y aviso de éxito. El objetivo es reducir duplicación y hacer el código más mantenible, no acelerar la descarga o el renderizado. No se atribuye al Hook ningún cambio de Lighthouse.

## Comparativa completa Antes vs. Después

| Puerto / aplicación                | Modo       | Performance antes | Performance después |      Δ | Accessibility antes → después | Best Practices antes → después | SEO antes → después | Captura posterior            |
| ---------------------------------- | ---------- | ----------------: | ------------------: | -----: | ----------------------------: | -----------------------------: | ------------------- | ---------------------------- |
| 3000 — Corporativo `/`             | Escritorio |                94 |                  92 |     −2 |                       96 → 96 |                        96 → 96 | 63 → 63             | `corporate-desktop.png`      |
| 3000 — Corporativo `/`             | Móvil      |                79 |                  73 |     −6 |                       96 → 96 |                        96 → 96 | 63 → 63             | `corporate-mobile.png`       |
| 3001 — Backoffice `/`              | Escritorio |                98 |                  97 |     −1 |                       91 → 91 |                        96 → 96 | 50 → 50             | `backoffice-desktop.png`     |
| 3001 — Backoffice `/`              | Móvil      |                90 |                  89 |     −1 |                       91 → 91 |                        96 → 96 | 50 → 50             | `backoffice-mobile.png`      |
| 3002 — Talent Pipeline Tracker `/` | Escritorio |                94 |                  94 |      0 |                     100 → 100 |                      100 → 100 | 60 → 60             | `talent-tracker-desktop.png` |
| 3002 — Talent Pipeline Tracker `/` | Móvil      |                94 |                  97 | **+3** |                     100 → 100 |                      100 → 100 | 60 → 60             | `talent-tracker-mobile.png`  |

Las categorías Accessibility, Best Practices y SEO permanecen iguales en las transcripciones disponibles. No se ven en las capturas los tiempos o valores de LCP, CLS, INP ni TTFB; TBT tampoco está registrado en la evidencia disponible. Esos datos quedan como **no disponibles**, no como cero ni como valores inferidos.

## Valoración honesta del impacto medido

- **Talent Tracker móvil:** 94→97 (+3 puntos) es el único aumento de Performance observado. Debe reportarse como resultado puntual de una captura, no como efecto demostrado del Hook. El refactor de estado de formularios no es una optimización de carga y no hay una relación causal validada.
- **Talent Tracker escritorio:** 94→94; no se observó variación en la puntuación transcrita.
- **Corporativo:** escritorio 94→92 (−2) y móvil 79→73 (−6). No hay datos de LCP ni trace que permitan saber si la prioridad de la imagen hero afectó el resultado. La bajada tampoco demuestra que el cambio lo causó.
- **Backoffice:** escritorio 98→97 y móvil 90→89 (−1 en ambas). Un punto puede reflejar variabilidad normal de una corrida y no identifica por sí mismo una regresión concreta.
- **Por qué pueden variar otras vistas en Codespace:** Lighthouse ejecuta una prueba de laboratorio y sus resultados dependen, entre otros factores, de CPU compartida y procesos de fondo del Codespace, calentamiento/caché del navegador, red y throttling simulados, latencia de recursos externos, carga/respuesta del API y variación entre corridas. No se registraron condiciones suficientes para aislar cada factor en estas capturas. Por eso la explicación es una posibilidad razonable, no una causa confirmada de cada delta.
- **Conclusión:** los resultados no muestran una mejora general de puntuación. Hay un +3 puntual, un cero y cinco valores menores; no es correcto elegir únicamente el +3 ni afirmar que el hero o el Hook mejoraron Core Web Vitals. La conclusión firme es que el cambio de código está documentado, las puntuaciones de las capturas varían y hace falta una prueba más controlada para estimar impacto.

Para medir tendencia se recomienda repetir cada escenario varias veces con el mismo build de producción, URL, navegador, configuración de dispositivo/throttling, estado de servicios y política de caché; guardar reportes JSON/HTML y comparar mediana y dispersión. Para evaluar experiencia real hacen falta datos de campo (CrUX o RUM). TBT de laboratorio, si se captura, no debe etiquetarse como INP.

## Verificación funcional y límites

Según `AUDIT.md`, `npm run build` del Tracker pasó y Jest pasó con 3 suites / 13 tests. Playwright conserva fallos y resultados discrepantes entre resúmenes disponibles; el diagnóstico de login/registro apunta a que los mocks no coinciden con las rutas `/api/...` que solicita el frontend. El caso del parámetro `next` del guard no tiene causa confirmada. Estos resultados funcionales no prueban una mejora de rendimiento, pero sí acotan el estado de verificación del código.

Este informe no vuelve a ejecutar Lighthouse ni las pruebas y no reemplaza los reportes detallados que no están disponibles. Se limita a resumir la evidencia existente y mantener separadas las mediciones, las hipótesis y los beneficios de mantenibilidad.
