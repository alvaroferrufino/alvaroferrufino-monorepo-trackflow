# Backoffice de TrackFlow

Interfaz web estática del Analizador de Incidencias. Envía archivos CSV a la API de TrackFlow, muestra sus métricas y errores de validación y permite descargar el último resultado en CSV. Se mantiene el stack HTML/CSS/JS estático. La autenticación compartida y el contrato de inventario se preparan en `lib/`; las páginas completas de inventario quedan fuera de este incremento.

También incluye el **Directorio de Proveedores** en `suppliers.html`, conectado a los endpoints FastAPI `/suppliers`. La página permite filtrar por país y categoría, registrar proveedores, actualizar tarifas y activar/suspender desde el listado. La API responde con errores visibles en la interfaz; las altas respetan las validaciones de moneda, tarifa y categorías del backend.

## Ejecución local

Desde la raíz del monorepo, instala las dependencias y arranca la API según [su documentación](../../services/api/README.md), en `http://localhost:8000`. En otra terminal:

```sh
python -m http.server 3000 --bind 127.0.0.1 --directory uis/backoffice
```

Abre `http://localhost:3000/`. Es necesario servir la interfaz por HTTP: la API admite CORS para los puertos locales `3000` y `5173`, pero no para `file://`. Si el puerto `3000` está ocupado, utiliza el `5173`. Las fuentes y los iconos Lucide se cargan desde Google Fonts y unpkg; la funcionalidad no depende de ellos.

Desde el Analizador, pulsa **Directorio de Proveedores** en la navegación lateral, o abre `http://localhost:3000/suppliers.html` directamente. Para mostrar los 15 registros iniciales, carga el seed una vez desde la raíz con `uv run seed`; puedes volver a ejecutarlo sin duplicar datos. Para capturas del PR, mantén ambos servidores en ejecución, abre la vista del directorio, deja seleccionados «Todos los países» y «Todas las categorías» y captura la tabla completa; si quieres mostrar interacciones, captura también el formulario de alta y el diálogo **Tarifa**.

En GitHub Codespaces, abre el puerto reenviado `3000`; el cliente cambia automáticamente `-3000.app.github.dev` por `-8000.app.github.dev` para acceder a la API. Asegúrate de que ambos puertos están reenviados y de que el navegador tiene acceso a ellos. En otros hosts, el cliente usa el mismo esquema y host en el puerto `8000`. La API debe autorizar el origen remoto exacto mediante `TRACKFLOW_CORS_ORIGINS`, como se explica en [su documentación](../../services/api/README.md).

El selector y la zona de arrastre envían el archivo inmediatamente. Los errores aparecen en pantalla; el último análisis correcto de la pestaña permanece visible si una solicitud falla. La descarga usa su identificador de análisis, sin verse afectada por otras pestañas o usuarios. El identificador se pierde al recargar la página; la API conserva hasta 100 análisis en memoria y los pierde al reiniciar.

Comprueba la selección de URL con `node --test uis/backoffice/tests/api-url.test.cjs`.

### Sesión y API de inventario

`login.html` autentica contra `POST /auth/login`. Las rutas de inventario deben incluir `lib/auth.js` y ejecutar `TrackFlowAuth.guard()` antes de renderizar contenido. El módulo `lib/inventory-api.js` centraliza las llamadas `/inventory`, adjunta el Bearer y normaliza errores. La URL se detecta para localhost/Codespaces o se configura en `window.TRACKFLOW_API_BASE_URL` / `localStorage` (`trackflow-api-base-url`). Para configuración local, copia `.env.example` como referencia; el HTML estático no carga variables `.env` automáticamente.

### Cliente de telemetría (Fase 2)

`lib/telemetry.js` expone `TrackFlowTelemetry.track(eventType, properties)`. La cola conserva el timestamp de captura y envía lotes de hasta 20 eventos o cada 10 segundos; al ocultar/cerrar la pestaña usa `sendBeacon`. Las peticiones HTTP fallidas se reintentan tres veces con backoff exponencial tras el intento inicial; al agotarse, el lote se descarta. Define `NEXT_PUBLIC_TELEMETRY_ENDPOINT` en el entorno que genera/inyecta la configuración global del frontend; `.env.example` documenta el valor local `http://localhost:8000/telemetry/events`. Como este backoffice es HTML estático y no carga `.env.local`, `lib/telemetry-config.js` solo aporta ese default local, que una configuración de entorno puede sobrescribir. Esta fase no instrumenta eventos de páginas, componentes, errores ni autenticación.
