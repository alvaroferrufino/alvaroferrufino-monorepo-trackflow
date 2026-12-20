# Reporte técnico de telemetría

**Nombre de la rama:** `feat/telemetry-report-endpoint`

**Commit de implementación:** `79bbed5`, enviado a `origin/feat/telemetry-report-endpoint`.

**Alcance:** consulta agregada de eventos técnicos y vista en el backoffice. No es un análisis de negocio ni un panel de seguridad.

## Objetivo general

La rama permite revisar algunas señales técnicas guardadas en `public.telemetry_events`: cuántos eventos se almacenaron cada día, qué tipos de eventos técnicos aparecen y cómo se comportan algunas mediciones de rendimiento web. La API entrega los resultados agregados y el backoffice los presenta en `/telemetry/`.

El flujo separa responsabilidades: SQL limita las filas por fecha, Pandas organiza y resume los datos, FastAPI ofrece el reporte, el proxy conserva la traducción de rutas usada por el backoffice y la página muestra tablas legibles. No se descargan los eventos completos al navegador.

## Piezas del proyecto

### 1. Pipeline de análisis con Pandas

`services/telemetry/analysis.py` contiene tres cálculos:

- **Eventos por día:** cuenta los eventos guardados para cada fecha UTC.
- **Eventos técnicos por tipo y día:** cuenta eventos de acceso, errores operativos, validaciones rechazadas y sesiones expiradas; también calcula qué proporción representa cada tipo dentro de los técnicos de ese día.
- **Resumen de Web Vitals:** agrupa por fecha, medida y familia de ruta; devuelve cuántas muestras hay y su promedio.

Antes de usar Pandas, cada consulta SQL selecciona solo el intervalo pedido mediante límites `timestamp >= inicio` y `timestamp < fin`. Los parámetros se envían separados de la consulta, y el análisis no escribe en la base de datos. Pandas convierte las fechas a UTC, agrupa las filas y devuelve estructuras que FastAPI puede serializar como JSON.

### 2. Endpoint cacheado

`GET /telemetry/report` acepta `start_date` y `end_date` en formato ISO 8601 con zona horaria. Si no se indican, usa los siete días anteriores; ese periodo predeterminado se redondea al minuto para que solicitudes cercanas compartan la misma clave de caché. Si una fecha no es válida, carece de zona horaria o el inicio no precede al final, la API responde HTTP 400.

La respuesta incluye `period` y `metrics`. El endpoint guarda el resultado en una caché en memoria durante **60 segundos (TTL)**. La primera solicitud de una combinación de fechas suele ser `MISS` y calcula las métricas; una repetición dentro del TTL puede ser `HIT` y reutilizar el resultado. La consulta de base de datos y Pandas se ejecuta fuera del hilo principal asíncrono, para no bloquear el manejo de otras solicitudes mientras realiza trabajo síncrono.

La caché es local al proceso: no comparte valores entre varios procesos de API. Tampoco coordina cambios de datos entre procesos. El TTL reduce cálculos repetidos, pero introduce hasta 60 segundos de posible retraso para reflejar eventos nuevos en una respuesta cacheada.

### 3. Proxy y armonía de rutas

El JavaScript del backoffice solicita `/api/telemetry/report`. `uis/proxy-server.js` recibe las rutas que empiezan por `/api/` y, para las rutas no especiales, elimina ese prefijo antes de enviarlas a FastAPI. Así, la ruta pública `/api/telemetry/report` llega a la ruta real `/telemetry/report`.

Esta elección sigue el comportamiento general que ya tiene el proxy para rutas de proveedores y telemetría; no se agregó una excepción exclusiva ni se cambió el servidor proxy. Mantener esa armonía evita que cada pantalla invente una traducción diferente. La contrapartida es que quien lea el frontend debe recordar que la ruta visible `/api/...` no siempre coincide literalmente con la ruta montada en FastAPI.

### 4. Vista `/telemetry/`

`uis/backoffice/telemetry/index.html` define la página y sus tablas; `telemetry.js` pide el reporte y coloca los resultados en el HTML. La vista resume los tres grupos de métricas y muestra fechas en UTC de forma compacta, con el valor ISO completo disponible como ayuda emergente. Las unidades de Web Vitals se explican en el encabezado, en vez de repetirse en cada fila.

Los datos se insertan como texto en celdas, no como HTML recibido de la API. Si la petición falla, la página muestra un mensaje de error en lugar de presentar el reporte como si se hubiera cargado.

## Decisiones y límites

- **Alcance estrictamente técnico:** el reporte muestra volumen de eventos, fallos y rendimiento web. No mide productividad, resultados de selección, calidad de negocio ni satisfacción de usuarios.
- **Sin `auth_failure_rate`:** no se calcula una tasa de fallos de autenticación porque los datos observados no contienen de forma consistente los eventos emparejados de inicio de sesión correcto y fallido. Hay `session_expired`, pero no basta para deducir un intento de acceso fallido. Inventar el denominador o equiparar una sesión expirada con un fallo produciría una métrica engañosa. Para añadirla correctamente habría que instrumentar y validar ambos resultados de inicio de sesión.
- **Intervalo explícito en SQL:** filtrar antes de cargar en Pandas limita el conjunto analizado y evita traer filas ajenas al periodo.
- **TTL de 60 segundos:** ahorra consultas repetidas y mantiene una frescura razonable para una pantalla operativa; no es actualización instantánea.
- **Trabajo síncrono fuera del ciclo asíncrono:** Pandas y el acceso SQL son síncronos; ejecutarlos en el grupo de hilos evita bloquear el ciclo que atiende solicitudes HTTP.
- **Caché en memoria:** simple y rápida para una instancia, pero cada proceso mantiene su propia copia. No se afirma coordinación entre workers.
- **No es un sistema de alertas:** la vista presenta agregados; no evalúa umbrales, no abre incidentes y no promete datos en tiempo real.

## Cómo comprobar que funciona

En la revisión de esta rama se hicieron comprobaciones HTTP en vivo y validaciones locales. Para repetir la revisión en un entorno configurado con base de datos y proxy disponibles:

1. Inicia la API y el proxy del backoffice según la configuración local del proyecto.
2. Solicita `GET http://localhost:8000/telemetry/report` dos veces. La primera respuesta debe ser HTTP 200 con `X-Telemetry-Cache: MISS`; una repetición dentro de 60 segundos debe ser HTTP 200 con `HIT`.
3. Repite la prueba con un intervalo explícito, por ejemplo `?start_date=2026-12-13T00:00:00Z&end_date=2026-12-20T00:00:00Z`: se espera `MISS` y después `HIT` para la misma clave.
4. Prueba una fecha mal formada y un intervalo invertido. Ambos deben responder HTTP 400.
5. Solicita `http://localhost:3001/api/telemetry/report` a través del proxy. La auditoría en vivo observó HTTP 200 y `HIT` cuando la misma clave ya estaba cacheada.
6. Abre `http://localhost:3001/telemetry/` para comprobar la vista. Si no hay datos en el periodo, las tablas pueden estar vacías; eso no implica que la ruta haya fallado.
7. Ejecuta las comprobaciones automatizadas de la rama: `node --test uis/backoffice/tests/telemetry.test.cjs`, `node --check uis/backoffice/telemetry/telemetry.js` y `.venv/bin/python -m compileall -q services/telemetry services/api/routes/telemetry.py`.

La auditoría reportó 11 pruebas de telemetría aprobadas, compilación Python y revisión sintáctica JavaScript correctas, además de `git diff --check` limpio. Las solicitudes HTTP en vivo confirmaron 200 `MISS`/`HIT`, 400 para entradas inválidas y 200 `HIT` a través del proxy. La revisión manual fue aprobada. Estas comprobaciones describen el entorno y momento revisados, no garantizan que una base de datos o servicio externo esté disponible en cualquier despliegue.

## Glosario breve

- **Telemetría:** señales resumidas sobre el funcionamiento de una aplicación.
- **Evento:** registro de una acción o hecho técnico, con fecha y tipo.
- **Agregación:** resumen de varias filas, por ejemplo contar eventos por día.
- **Pandas:** biblioteca de Python para organizar y resumir tablas de datos.
- **Endpoint:** dirección HTTP de una operación de la API.
- **Proxy:** intermediario que recibe una solicitud y la reenvía al servicio correspondiente.
- **Ruta:** parte de la dirección que identifica qué operación o página se solicita.
- **UTC:** referencia horaria común que evita depender de la zona local de cada equipo.
- **TTL:** tiempo máximo que un valor guardado en caché se considera vigente; aquí, 60 segundos.
- **Caché:** almacenamiento temporal de un resultado para reutilizarlo en solicitudes repetidas.
- **MISS / HIT:** `MISS` significa que no había un resultado reutilizable; `HIT`, que se encontró uno vigente.
- **Web Vitals:** medidas del navegador relacionadas con velocidad y respuesta percibidas.
- **Worker / proceso:** instancia de la aplicación que atiende solicitudes; una caché en memoria pertenece a su proceso.
- **HTTP 200 / 400:** 200 indica que la solicitud se atendió correctamente; 400 indica que los parámetros enviados no son válidos.

## Cierre

`feat/telemetry-report-endpoint` añade un reporte técnico de telemetría que consulta solo el periodo solicitado, calcula tres grupos de métricas y los muestra en el backoffice. El TTL reduce trabajo repetido, mientras el proxy mantiene las rutas del frontend alineadas con las de FastAPI. Se omite `auth_failure_rate` porque los datos disponibles no permiten medirla honestamente. El commit de implementación `79bbed5` fue enviado a `origin`; el PR no se abrió automáticamente.
