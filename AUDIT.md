# Auditoría de Rendimiento Frontend

**Rama:** `feat/frontend-performance-audit`  
**Estado:** comparación de seis capturas before y seis after informadas por el usuario (2026-12-06). Las categorías tienen valores transcritos; LCP, CLS, INP y TTFB no aparecen en las capturas y quedan como `no visible en captura`. Sin reportes JSON/HTML, auditorías detalladas y condiciones repetibles, no se atribuyen cambios de puntuación a una causa concreta.
**Alcance actual y futuro:** sitio corporativo (`uis/public/`), backoffice (`uis/backoffice/`) y Talent Pipeline Tracker (`uis/talent-pipeline-tracker/`). El Tracker queda incluido explícitamente en este proyecto y en auditorías frontend posteriores.

## Contexto de aplicaciones y ejecución

| Aplicación              | Fuente / tecnología                     | Producción declarada                                              |                          Puerto público | URL a medir                                                                        |
| ----------------------- | --------------------------------------- | ----------------------------------------------------------------- | --------------------------------------: | ---------------------------------------------------------------------------------- |
| Sitio corporativo       | `uis/public/`, HTML/CSS/JS estático     | Docker Compose: servicio `uis`, servido por `uis/proxy-server.js` |                                    3000 | `http://localhost:3000/`                                                           |
| Backoffice              | `uis/backoffice/`, HTML/CSS/JS estático | Mismo servicio Compose; `uis/backoffice/` como raíz estática      |                                    3001 | `http://localhost:3001/`                                                           |
| Talent Pipeline Tracker | `uis/talent-pipeline-tracker/`, Next.js | `npm run build` + `npm run start`; Compose agrega proxy público   | 3002 (proxy Compose), Next interno 3003 | `http://localhost:3002/` en Compose; `http://localhost:3003/` en ejecución directa |

El backoffice no tiene `package.json` ni scripts `build`/`start`: es estático y en la arquitectura de producción se sirve con el servicio Node proxy de `uis`. El puerto 3001 se confirma en `docker-compose.yml`/`uis/proxy-server.js`. Las pantallas internas pueden requerir sesión/datos; medir además `/login.html`, `/incident-manager.html`, `/suppliers.html` y una ruta de inventario acordada.

### Verificación de ejecución (2026-12-06)

- `docker compose ps` muestra `uis` publicando `0.0.0.0:3000-3001->3000-3001/tcp` y `tracker` publicando `0.0.0.0:3002->3002/tcp`.
- Se verificaron respuestas HTTP 200 en `http://localhost:3000/`, `http://localhost:3001/`, `http://localhost:3002/`, y en `http://localhost:3001/login.html` y `/incident-manager.html`.
- En el contenedor `uis`, el proxy Node escucha en 3000 y 3001. El Tracker completó `next build`; `next start` quedó listo en `127.0.0.1:3003`, detrás del proxy público 3002.
- Así, 3001 está publicado, escuchando y sirviendo; la evidencia no apunta a una omisión de Compose. Que VS Code/Codespaces no lo muestre como activo parece ser un estado de detección/reenvío de Ports, pero no se determinó la causa exacta. Probar **Forward Port** manualmente para 3001 y abrir la URL reenviada.
- Los logs de `uis` contienen respuestas 404 del proxy a `/api/health` y `/api/incidents`. Se anotan sin concluir que afecten a la carga HTML; comprobar el estado de API/datos en la ejecución Lighthouse y no medir rutas autenticadas con sesión/datos no representativos.
- Se intentó ejecutar `npx --yes lighthouse` con el Chromium de Playwright ya presente. El navegador no pudo arrancar porque falta `libcups.so.2`; esta tabla refleja los valores transcritos por el usuario de las capturas, no una reproducción independiente.

## Comparativa Lighthouse — valores visibles transcritos (2026-12-06)

Se recibieron seis capturas PNG en cada carpeta (`audit/before/` y `audit/after/`). Los puntajes son transcripciones provistas por el usuario. LCP, CLS, INP y TTFB quedan explícitamente como `no visible en captura`; TBT no fue transcrito. No se dispone de versión de Chrome/Lighthouse, condiciones de red, detalle de auditorías ni reportes JSON/HTML. Performance es una puntuación de laboratorio, no una métrica de campo. La diferencia de una corrida no prueba mejora o regresión atribuible a un cambio.

| Aplicación / ruta        | Modo    | Performance before → after (Δ) | Accessibility before → after | Best Practices before → after | SEO before → after | LCP / INP / CLS / TTFB | Captura after                |
| ------------------------ | ------- | -----------------------------: | ---------------------------: | ----------------------------: | -----------------: | ---------------------- | ---------------------------- |
| Corporativo `/` (`3000`) | Desktop |                   94 → 92 (−2) |                      96 → 96 |                       96 → 96 |            63 → 63 | no visible en captura  | `corporate-desktop.png`      |
| Corporativo `/` (`3000`) | Mobile  |                   79 → 73 (−6) |                      96 → 96 |                       96 → 96 |            63 → 63 | no visible en captura  | `corporate-mobile.png`       |
| Backoffice `/` (`3001`)  | Desktop |                   98 → 97 (−1) |                      91 → 91 |                       96 → 96 |            50 → 50 | no visible en captura  | `backoffice-desktop.png`     |
| Backoffice `/` (`3001`)  | Mobile  |                   90 → 89 (−1) |                      91 → 91 |                       96 → 96 |            50 → 50 | no visible en captura  | `backoffice-mobile.png`      |
| Tracker `/` (`3002`)     | Desktop |                    94 → 94 (0) |                    100 → 100 |                     100 → 100 |            60 → 60 | no visible en captura  | `talent-tracker-desktop.png` |
| Tracker `/` (`3002`)     | Mobile  |                   94 → 97 (+3) |                    100 → 100 |                     100 → 100 |            60 → 60 | no visible en captura  | `talent-tracker-mobile.png`  |

Los seis PNG posteriores están guardados en `audit/after/`; sus nombres corresponden a los de `audit/before/`. Accessibility, Best Practices y SEO permanecen iguales. Performance bajó 1–6 puntos en cinco comparaciones y subió 3 en Tracker móvil. No se atribuyen estas diferencias a los cambios: las capturas puntuales varían por estado del servidor/API, carga del host, navegador, caché, red/throttling y variabilidad de laboratorio. Para evaluar tendencia hacen falta varias corridas equivalentes (idealmente mediana) y reportes detallados.

### Ejecución de pruebas y revisión de fallos

- Tracker: `npm run build` pasó; Jest pasó con 3 suites y 13 tests.
- Playwright: el resumen previo de la corrida era 32/35, pero el último log completo disponible registra 5 fallos/30 aprobados, incluidos los tres de autenticación y fallos adicionales en perfil y smoke de backoffice. Se conserva esta discrepancia y no se presenta como una única corrida reproducible.
- Los tres fallos de login, registro y guard no proceden de `usePasswordForm`: ese Hook solo lo importan las páginas de reset/cambio; la suite cubre login/register/guard.
- Causa observada para login/registro: los tests interceptan `https://trackflow-api.test/auth/login` y `/users`, mientras `app/lib/auth.ts` crea rutas `/api/...` y `next.config.ts` las reescribe al API. El mock no coincide: login no obtiene fixture y registro llega al backend configurado, devolviendo un JWT distinto. No hay evidencia de que un token persistido del entorno causara esos fallos.
- Guard: la salida observada es `/login` sin query, aunque el `AuthGuard` local genera `next` a partir de pathname y search. La traza confirma el resultado, pero no la causa exacta de pérdida; hace falta reproducir con servidor limpio y test aislado. No se atribuye a estado de sesión ni al Hook sin esa verificación.
- No se cambió la autenticación en este cierre. La reparación recomendada es alinear los mocks con `/api/auth/login` y `/api/users` o configurar proxy determinista; aislar el guard con almacenamiento vacío y servidor no reutilizado, sin desactivar controles ni sembrar token en esa prueba.

### Refactorización entregada

El commit `d17e444` extrae `usePasswordForm` para compartir estado de contraseña/confirmación, busy/error, validación de igualdad y ciclo asíncrono. Las páginas conservan reglas propias: reset valida token y usa `fetch` público; cambio requiere sesión/contraseña actual, usa `protectedApiFetch` y presenta su aviso. La motivación es reducir duplicación y facilitar mantenimiento; no se afirma una mejora de CWV ni de Lighthouse por este Hook.

## Hallazgos de código y causas raíz posibles (scores no atribuyen causa)

Los puntajes por categoría no identifican auditorías fallidas concretas. Las observaciones siguientes son causas raíz potenciales verificadas en el código para inspeccionar en un reporte detallado, pero no se etiquetan como causa confirmada del score. En particular, LCP/INP/CLS/TTFB no son visibles: no se atribuye una regresión de Core Web Vitals.

| ID   | Área/archivo                                 | Observación verificable                                                                                                                                | Impacto a confirmar                                                                                     | Evidencia/acción propuesta                                                                                                  |
| ---- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| P-01 | `uis/public/index.html`                      | Imágenes remotas de Unsplash usan `<img>` y no declaran atributos `width`/`height`; imágenes de hero y tarjetas usan `loading="lazy"`.                 | Reserva de espacio/CLS ausente en HTML; lazy-loading del recurso principal del hero puede retrasar LCP. | Definir dimensiones/aspect-ratio y prioridad por contexto; elegir formatos/tamaños adecuados y comparar Lighthouse/Network. |
| P-02 | `uis/backoffice/README.md`                   | Iconos Lucide y fuentes dependen de Google Fonts/unpkg externos (documentado).                                                                         | Coste de conexiones externas y disponibilidad; posible bloqueo/FOIT depende del CSS y red.              | Inspeccionar hojas CSS, `font-display`, waterfall y estrategia de fallback; considerar alojamiento local/`swap`.            |
| P-03 | `uis/talent-pipeline-tracker/app/layout.tsx` | Geist se importa de `next/font/google`; este mecanismo gestiona la fuente en build.                                                                    | No asumir fallo de `font-display`; verificar CSS compilado y reporte antes de señalarlo.                | Confirmar `font-display` emitido y CLS/LCP en producción.                                                                   |
| P-04 | `uis/talent-pipeline-tracker/app/page.tsx`   | Listado cliente obtiene registros paginados en un bucle y procesa todos para filtrar/verificar duplicados; rutas principales usan hooks/fetch cliente. | Volumen elevado puede aumentar trabajo de red y CPU/hidratación; requiere fixture de volumen y perfil.  | Medir número/tamaño de solicitudes y long tasks; proponer paginación/filtro en servidor si contrato lo permite.             |
| P-05 | Tracker                                      | Búsqueda inicial no encontró `<img>` en `app/**/*.tsx`; no declarar problema de imágenes del Tracker sin revisar `public/` y uso real.                 | Pendiente.                                                                                              | Auditar recursos de rutas medidas y tamaños de bundle.                                                                      |

### Correlación cautelosa por aplicación

- **Corporativo — Performance 79 móvil / 94 desktop; SEO 63 en ambas capturas.** El score móvil es 15 puntos inferior al desktop, pero faltan auditorías y valores de carga para explicarlo. En `uis/public/index.html`, se carga Tailwind por CDN, Manrope desde Google Fonts y fotografías remotas de Unsplash. El `img` del hero (identificable por `alt="Paquetes logísticos TrackFlow"`) usa `loading="lazy"` y no declara `width`/`height`: es hipótesis para comprobar como prioridad/LCP y reserva de espacio/CLS, no prueba de que fuera LCP ni de que ocurriera desplazamiento. La página sí incluye description, Open Graph, JSON-LD y H1; no se atribuye el SEO 63 a la ausencia de esos elementos. Hace falta el detalle SEO (canonical, indexabilidad, etc.) antes de cambiar.
- **Backoffice — Performance 90 móvil / 98 desktop; SEO 50.** En `uis/backoffice/index.html`, el `<head>` tiene title y viewport pero no description ni Open Graph; podría coincidir con auditorías de metadatos, sin confirmar cuál explica el 50. Google Fonts y Lucide unpkg son terceros visibles, pero no se atribuye impacto de Performance sin waterfall/trace. Los scripts de aplicación llevan `defer`.
- **Tracker — Performance 94 en ambos; SEO 60.** Los scores no demuestran por sí solos un problema de rendimiento. No se atribuye SEO a `next/font/google` ni a render cliente sin auditorías específicas. Revisar el HTML servido y los criterios marcados en Lighthouse.

### Duplicaciones concretas candidatas (confirmadas en código)

1. **Backoffice, errores de API:** `uis/backoffice/app.js` y `uis/backoffice/suppliers.js` repiten `showError`/`clearError` y conversión de errores HTTP. Diferencia: `suppliers.js` formatea `detail` cuando es lista (`loc`/`msg`), mientras `app.js` acepta string. Candidato seguro: extraer formateador puro con ambos formatos; mantener el DOM y mensajes propios por pantalla. No unificar bloques `catch` completos.
2. **Inventario inbound/outbound:** `uis/backoffice/inventory/orders/inbound/inbound.js` y `.../outbound/outbound.js` repiten derivación de `articleName`/`articleKey`, `populateSelect`, agrupación y actualización de variantes. No compartir `productSize` sin preservar que inbound infiere desde SKU sin restricción de categoría y outbound solo en `fashion` para no confundir volúmenes/modelos con tallas. Candidato: helpers puros de nombre/clave/select con fixtures de categorías y SKU.
3. **Tracker, formularios de contraseña:** `app/reset-password/page.tsx` y `app/account/change-password/page.tsx` repiten confirmación, estado busy/error y envío asíncrono. Los contratos difieren: reset valida token y llama `fetch` público; cambio requiere contraseña actual y `protectedApiFetch`, limpia campos y presenta aviso de éxito. Si se extrae Hook, limitarlo a estado/validación realmente común; mantener autorización, endpoints y mensajes de negocio en cada página.

## Duplicación concreta detectada y refactorización candidata

| ID   | Duplicación                                                                                  | Archivos                                                                                           | Extracción propuesta                                                                                                                     | Consideraciones                                                                                                      |
| ---- | -------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| D-01 | Manejo de banner de error (`showError`/`clearError`) y conversión de error de respuesta HTTP | `uis/backoffice/app.js` y `uis/backoffice/suppliers.js`                                            | Módulo compartido `uis/backoffice/lib/ui-feedback.js` y/o `api-errors.js` con selectores inyectados para mantener independencia del DOM. | Hay diferencias en tratamiento de `detail` como lista en proveedores; conservar y probar ambos contratos.            |
| D-02 | Derivación de tamaño/nombre/clave de artículo y selección de variantes                       | `uis/backoffice/inventory/orders/inbound/inbound.js` y `.../outbound/outbound.js`                  | Funciones puras compartidas para normalizar producto, tamaño y clave; valorar hook solo si se migra a React.                             | Inbound/outbound tienen diferencias funcionales de stock/tracking; compartir lógica pura, no mezclar flujos enteros. |
| D-03 | Confirmación, estado busy/error y envío asíncrono de formularios de contraseña               | `uis/talent-pipeline-tracker/app/account/change-password/page.tsx` y `app/reset-password/page.tsx` | Hook reutilizable limitado a estado/ejecución; cada página conserva endpoint, autorización, validación de token y éxito propio.          | Reset usa `fetch` y token; cambio usa `protectedApiFetch` y contraseña actual. No abstraer reglas de negocio.        |

## Análisis de causa raíz — evidencia y pendientes

| Hallazgo                                        | Métrica/elemento Lighthouse                    | Causa raíz confirmada (archivo/línea)                                                                                          | Evidencia (reporte, trace, Network)                                         | Severidad      | Confianza                                                    | Cambio propuesto                                                                                      | Riesgo/regresión                                              |
| ----------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- | -------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| Corporativo: Performance mobile 79 / desktop 94 | Score agregado; LCP/CLS/INP/TTFB no visibles   | Hipótesis: CDN CSS, fuente e imágenes remotas; hero con `loading="lazy"` sin dimensiones declaradas en `uis/public/index.html` | Capturas con score transcrito + fuente; falta trace, waterfall y auditorías | No determinada | Baja para atribuir score; alta para markup                   | Obtener reporte/trace; si el hero es LCP, ajustar carga/prioridad y reservar ratio con medidas reales | Cambios prematuros pueden competir por red o alterar layout   |
| Backoffice: SEO 50                              | Score SEO; auditoría individual no visible     | `<head>` de `uis/backoffice/index.html` incluye title/viewport pero no description/OG                                          | Captura con score transcrito + HTML; falta detalle SEO                      | No determinada | Media como posible hallazgo; baja como causa del score total | Consultar auditorías Lighthouse y decidir metadatos apropiados para herramienta interna               | Metadatos pueden indexar interfaz interna de forma no deseada |
| Backoffice: Performance mobile 90 / desktop 98  | Score agregado; métricas de tiempo no visibles | Google Fonts y Lucide unpkg externos en `uis/backoffice/index.html`; impacto sin medir                                         | Captura con score transcrito + HTML; falta waterfall/trace                  | No determinada | Baja                                                         | Medir transferencia/render antes de cambiar hosting o dependencias                                    | Cambios pueden alterar fuente/íconos y fallback               |

## Plan de refactorización y verificación

| Prioridad | Cambio                                                                                     | Apps/rutas            | Métrica objetivo                         | Prueba funcional                          | Resultado después                               |
| --------- | ------------------------------------------------------------------------------------------ | --------------------- | ---------------------------------------- | ----------------------------------------- | ----------------------------------------------- |
| P0        | Corregir dimensiones/reserva de imágenes críticas y prioridad de carga basada en evidencia | Corporativo           | CLS y LCP                                | Repetir flujo/página; revisar visualmente | Pendiente                                       |
| P1        | Extraer manejo de errores compartido, preservando diferencias de payload                   | Backoffice            | Mantenibilidad; sin regresión de UX      | Tests unitarios/Node y rutas              | Pendiente                                       |
| P1        | Extraer helpers de producto/variantes puros                                                | Backoffice inventario | Menos lógica duplicada                   | Tests inbound/outbound                    | Pendiente                                       |
| P1        | Extraer estado/validación común a `usePasswordForm` y mantener contratos por página        | Tracker reset/cambio  | Mantenibilidad; no se declara mejora CWV | Build Next y tests de auth; humo UI       | Build y 13 tests unitarios pasan; falta humo UI |
| P1        | Hero corporativo pasa a `loading="eager"`/`fetchpriority="high"`                           | Corporativo `/`       | Candidato LCP (no medido)                | HTTP 200 y comparar trace/Lighthouse      | HTTP 200; before/after pendiente                |
| P2        | Revisar fuentes externas y carga de cliente/listado con perfiles                           | Backoffice + Tracker  | LCP, INP/TBT y bytes transferidos        | Smoke de login/listado/formularios        | Pendiente                                       |

## Criterios de comparación

- Comparar la misma URL, build de producción, dispositivo, throttling y condiciones de API.
- Ejecutar varias muestras y reportar mediana; conservar todas las salidas, no elegir la mejor corrida.
- Lighthouse ofrece TBT como proxy de laboratorio para INP; no equivale a INP de campo.
- Separar la evidencia observada en código de las métricas medidas y de las hipótesis.
- No incluir credenciales, tokens ni datos personales en reportes o capturas.

## Comandos de producción

**Sitio corporativo + backoffice (Compose):** desde la raíz, requiere Docker/Compose configurado y la configuración de entorno del proyecto. El servicio sirve ambos puertos en modo producción; no existe build frontend separado para las páginas estáticas.

```sh
docker compose up --build -d uis
```

URLs: `http://localhost:3000/` (corporativo), `http://localhost:3001/` (backoffice).

**Talent Pipeline Tracker (Compose):** construye Next.js y arranca `next start` a través del script del servicio, publicando el proxy en 3002.

```sh
docker compose up --build -d tracker
```

URL: `http://localhost:3002/`.

**Talent Pipeline Tracker (directo, sin proxy Compose):** desde la raíz del monorepo, usar una terminal para cada comando. Requiere dependencias instaladas y `NEXT_PUBLIC_API_URL`/configuración de API apropiada; `npm run start` usa por defecto 3000 si no se indica puerto.

```sh
cd uis/talent-pipeline-tracker
npm ci
npm run build
npm run start -- --hostname 0.0.0.0 --port 3003
```

URL: `http://localhost:3003/`. Esta ejecución directa no reproduce el proxy Compose ni garantiza conectividad a la API; para una medición funcional preferir Compose y la URL 3002. No iniciar el modo directo y Compose simultáneamente si colisionan puertos.
