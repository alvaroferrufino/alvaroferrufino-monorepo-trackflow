# Auditoría de Rendimiento Frontend

**Rama:** `feat/frontend-performance-audit`  
**Estado:** baseline visual capturada en seis screenshots Lighthouse, pero sus valores numéricos no se han podido extraer en este entorno. No se deben inferir ni inventar puntuaciones a partir de la mera presencia de capturas. Las observaciones de código permanecen como hipótesis hasta correlacionarlas con métricas detalladas.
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
- Se intentó ejecutar `npx --yes lighthouse` con el Chromium de Playwright ya presente. El navegador no pudo arrancar porque falta `libcups.so.2`; no se generó reporte ni puntuación. Por ello, la tabla siguiente sigue pendiente.

## Lighthouse inicial — capturas disponibles, valores pendientes

Se recibieron seis capturas PNG en `audit/before/`, una por aplicación y modo. En este entorno la lectura visual no está soportada y no hay herramienta OCR instalada; las imágenes tienen resolución cercana a 1900×970, por lo que ni siquiera el nombre `mobile` garantiza que correspondan a un viewport móvil emulado. No se consignan puntuaciones, métricas, fecha, URL ni condiciones que no puedan verificarse. Las capturas no sustituyen los reportes JSON/HTML con métricas y auditorías detalladas. Para completar la baseline, adjuntar esos reportes y registrar Chrome/Lighthouse, URL, viewport, throttling y estado de API/datos.

| Aplicación / ruta | Modo       | Fecha     | Lighthouse | Performance | Accessibility | Best Practices | SEO | LCP | INP/TBT | CLS | Artefacto `audit/before/` |
| ----------------- | ---------- | --------- | ---------: | ----------: | ------------: | -------------: | --: | --: | ------: | --: | ------------------------- |
| Corporativo `/`   | Móvil (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `corporate-mobile.png` |
| Corporativo `/`   | Escritorio (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `corporate-desktop.png` |
| Backoffice `/`    | Móvil (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `backoffice-mobile.png` |
| Backoffice `/`    | Escritorio (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `backoffice-desktop.png` |
| Tracker `/`       | Móvil (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `talent-tracker-mobile.png` |
| Tracker `/`       | Escritorio (según nombre) | No verificable | No legible | No legible | No legible | No legible | No legible | No legible | No legible | No legible | `talent-tracker-desktop.png` |

## Hallazgos de código preliminares (no sustituyen la medición)

| ID   | Área/archivo                                 | Observación verificable                                                                                                                                | Impacto a confirmar                                                                                     | Evidencia/acción propuesta                                                                                                  |
| ---- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| P-01 | `uis/public/index.html`                      | Imágenes remotas de Unsplash usan `<img>` y no declaran atributos `width`/`height`; imágenes de hero y tarjetas usan `loading="lazy"`.                 | Reserva de espacio/CLS ausente en HTML; lazy-loading del recurso principal del hero puede retrasar LCP. | Definir dimensiones/aspect-ratio y prioridad por contexto; elegir formatos/tamaños adecuados y comparar Lighthouse/Network. |
| P-02 | `uis/backoffice/README.md`                   | Iconos Lucide y fuentes dependen de Google Fonts/unpkg externos (documentado).                                                                         | Coste de conexiones externas y disponibilidad; posible bloqueo/FOIT depende del CSS y red.              | Inspeccionar hojas CSS, `font-display`, waterfall y estrategia de fallback; considerar alojamiento local/`swap`.            |
| P-03 | `uis/talent-pipeline-tracker/app/layout.tsx` | Geist se importa de `next/font/google`; este mecanismo gestiona la fuente en build.                                                                    | No asumir fallo de `font-display`; verificar CSS compilado y reporte antes de señalarlo.                | Confirmar `font-display` emitido y CLS/LCP en producción.                                                                   |
| P-04 | `uis/talent-pipeline-tracker/app/page.tsx`   | Listado cliente obtiene registros paginados en un bucle y procesa todos para filtrar/verificar duplicados; rutas principales usan hooks/fetch cliente. | Volumen elevado puede aumentar trabajo de red y CPU/hidratación; requiere fixture de volumen y perfil.  | Medir número/tamaño de solicitudes y long tasks; proponer paginación/filtro en servidor si contrato lo permite.             |
| P-05 | Tracker                                      | Búsqueda inicial no encontró `<img>` en `app/**/*.tsx`; no declarar problema de imágenes del Tracker sin revisar `public/` y uso real.                 | Pendiente.                                                                                              | Auditar recursos de rutas medidas y tamaños de bundle.                                                                      |

## Duplicación concreta detectada y refactorización candidata

| ID              | Duplicación                                                                                  | Archivos                                                                                           | Extracción propuesta                                                                                                                     | Consideraciones                                                                                                      |
| --------------- | -------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| D-01            | Manejo de banner de error (`showError`/`clearError`) y conversión de error de respuesta HTTP | `uis/backoffice/app.js` y `uis/backoffice/suppliers.js`                                            | Módulo compartido `uis/backoffice/lib/ui-feedback.js` y/o `api-errors.js` con selectores inyectados para mantener independencia del DOM. | Hay diferencias en tratamiento de `detail` como lista en proveedores; conservar y probar ambos contratos.            |
| D-02            | Derivación de tamaño/nombre/clave de artículo y selección de variantes                       | `uis/backoffice/inventory/orders/inbound/inbound.js` y `.../outbound/outbound.js`                  | Funciones puras compartidas para normalizar producto, tamaño y clave; valorar hook solo si se migra a React.                             | Inbound/outbound tienen diferencias funcionales de stock/tracking; compartir lógica pura, no mezclar flujos enteros. |
| D-03 (opcional) | Estado de formulario de contraseña: valores de contraseña/confirmación, busy/error y envío   | `uis/talent-pipeline-tracker/app/account/change-password/page.tsx` y `app/reset-password/page.tsx` | Custom Hook `usePasswordSubmission` o componentes de campo compartidos.                                                                  | Diferentes endpoints y reglas/token; parametrizar explícitamente, no ocultar reglas de negocio.                      |

## Análisis de causa raíz — completar con evidencia

| Hallazgo  | Métrica/elemento Lighthouse | Causa raíz confirmada (archivo/línea) | Evidencia (reporte, trace, Network) | Severidad | Confianza | Cambio propuesto | Riesgo/regresión |
| --------- | --------------------------- | ------------------------------------- | ----------------------------------- | --------- | --------- | ---------------- | ---------------- |
| Pendiente | —                           | —                                     | —                                   | —         | —         | —                | —                |

## Plan de refactorización y verificación

| Prioridad | Cambio                                                                                     | Apps/rutas            | Métrica objetivo                    | Prueba funcional                          | Resultado después |
| --------- | ------------------------------------------------------------------------------------------ | --------------------- | ----------------------------------- | ----------------------------------------- | ----------------- |
| P0        | Corregir dimensiones/reserva de imágenes críticas y prioridad de carga basada en evidencia | Corporativo           | CLS y LCP                           | Repetir flujo/página; revisar visualmente | Pendiente         |
| P1        | Extraer manejo de errores compartido, preservando diferencias de payload                   | Backoffice            | Mantenibilidad; sin regresión de UX | Tests unitarios/Node y rutas              | Pendiente         |
| P1        | Extraer helpers de producto/variantes puros                                                | Backoffice inventario | Menos lógica duplicada              | Tests inbound/outbound                    | Pendiente         |
| P2        | Revisar fuentes externas y carga de cliente/listado con perfiles                           | Backoffice + Tracker  | LCP, INP/TBT y bytes transferidos   | Smoke de login/listado/formularios        | Pendiente         |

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
