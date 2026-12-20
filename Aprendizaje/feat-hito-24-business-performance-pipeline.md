# Hito 24, Parte 2 — Pipeline resiliente de desempeño de negocio

**PR:** #27  
**Merge commit:** `1de24f6`  
**Commit de implementación:** `9551034`  
**Rama de implementación:** `feat/hito-24-resilient-pipeline`

## Qué se construyó

Se implementó un pipeline semanal para producir el informe **Weekly Warehouse & Client Performance**. A diferencia de `GET /telemetry/report`, que agrega telemetría técnica, este reporte organiza indicadores de negocio por almacén, cliente y semana ISO UTC. Cada fila representa una combinación `(warehouse, client_id, week_start)` y contiene volumen inbound, pedidos outbound, eventos de umbral de stock, discrepancias y tasa de discrepancias.

Los eventos de entrada admitidos son `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered` e `inventory_discrepancy_detected`. La semana se define como un intervalo UTC completo de lunes a lunes, con extremo final exclusivo. Reprocesar la semana cerrada permite incorporar eventos tardíos sin depender de un cursor frágil.

## Cómo funciona cada pieza

1. **Entry point y orquestación — `data/pipelines/pipeline.py`:** define `weekly_warehouse_client_performance_flow` y permite la ejecución CLI. El flow coordina extracción, transformación, diagnóstico y delegación al core de persistencia.
2. **Extracción — `extract_task`:** consulta los eventos elegibles en una ventana acotada. Usa dos reintentos Prefect, con cinco segundos entre reintentos, y `NO_CACHE`: una extracción no debe reutilizar datos antiguos cuando la fuente puede haber cambiado.
3. **Transformación — `transform_task`:** valida dimensiones y cantidades, elimina duplicados por `event_id`, determina semana ISO UTC y calcula agregados por cliente y almacén. Usa `task_input_hash` y una expiración de caché de **una hora**: solo un lote de entrada idéntico tiene la misma clave; la duración evita repetir cómputo durante el periodo sin dejar un resultado cacheado indefinidamente.
4. **Diagnóstico opcional — `diagnostics_task`:** registra filas calculadas, rechazadas y duplicados. El flow inspecciona el estado de esta task y, si falla, emite una advertencia pero continúa la carga. El diagnóstico mejora observabilidad, pero no es requisito para publicar un agregado válido.
5. **Persistencia y recuperación — `weekly_warehouse_client_performance.py`:** mantiene el ciclo de vida del run y usa bloqueo advisory para evitar ejecuciones concurrentes del pipeline. Las tablas destino pertenecen al esquema separado `reporting`.
6. **Migración — `services/api/migrations/20261216_001_create_business_reporting.sql`:** crea la tabla semanal y `pipeline_runs`, con claves, restricciones, estado, ventana, conteos, checkpoint, request ID y resumen de error.
7. **API — `services/reporting/routes.py`:** ofrece consultas de reportes y runs, y un endpoint de disparo manual. Las rutas delegan la lógica de cálculo al pipeline en vez de implementar ETL duplicado.
8. **Contrato y operación — `data/pipelines/PIPELINE_DESIGN.md`:** documenta origen, eventos permitidos, ventanas, indicadores, operación semanal y comando CLI.

## Decisiones técnicas y por qué

### Prefect 3

Prefect 3 separa la ejecución en **flow** (el recorrido de alto nivel) y **tasks** (pasos individuales con política propia). Esto permite expresar explícitamente reintentos y caché, y observar el estado de cada unidad sin escribir un orquestador casero. La dependencia del proyecto es `prefect>=3`.

### Caché de transformación de una hora

La transformación es determinista para un mismo lote. Una clave derivada del input permite reutilizar el resultado solo si se repiten los mismos eventos. Una hora reduce cómputo redundante en reintentos inmediatos; la extracción, que puede observar cambios en la fuente, se mantiene sin caché.

### Diagnósticos no bloqueantes

Los diagnósticos no cambian el contenido de negocio persistido. Hacerlos bloqueantes podría impedir un reporte válido por un problema secundario de logging o telemetría del pipeline; por eso se registra el fallo y se continúa con la carga principal.

### Upsert idempotente, sin DELETE por ventana

La restricción única `(warehouse, client_id, week_start)` da una identidad estable al agregado. `INSERT ... ON CONFLICT ... DO UPDATE` inserta los resultados nuevos y actualiza los ya calculados al reproducir una semana. No se borra primero toda la ventana: ese patrón podría eliminar temporalmente agregados de otros grupos o interferir con una ejecución concurrente. El upsert conserva la semántica de recomputación sin ese intervalo destructivo.

### Aislamiento de `public.telemetry_events`

La tabla fuente se trata como append-only y estrictamente de solo lectura para este pipeline. Se consulta dentro de una ventana; resultados y auditoría se escriben en `reporting`. Así se preserva el registro original y se evita acoplar la salida analítica al almacenamiento de telemetría.

## Pruebas y evidencia

La suite específica `services/api/tests/test_business_reporting_pipeline.py` cubre agregación, validación, semanas UTC, aislamiento de clientes, repetición idempotente en un motor SQLite aislado, configuración Prefect, diagnóstico no bloqueante, reutilización efectiva de caché y contratos HTTP con mocks. Resultado registrado: **8/8 pruebas enfocadas**. La suite completa registró **103/103 pruebas**, además de 15 subtests.

La prueba de idempotencia usa una base SQLite aislada que adapta sintaxis PostgreSQL concreta; demuestra el camino de carga y la unicidad en fixture, pero no sustituye una integración contra PostgreSQL/Supabase desplegado.

## Qué quedó fuera o pendiente

- No se modificaron `services/telemetry/analysis.py`, la implementación del router de telemetría ni `GET /telemetry/report`.
- No se insertaron fixtures en `public.telemetry_events`. En el entorno de validación, sus políticas RLS y su carácter append-only impiden una prueba artificial de escritura; el intento previo fue rechazado y se confirmó que no dejó filas. No se debe quitar RLS ni borrar eventos para probar este pipeline.
- La validación HTTP confirmó `/openapi.json` y los dos endpoints GET con respuestas 200. El POST se probó con TestClient y mocks; no se ejecutó manualmente contra una base real, porque dispara una ejecución y escribe estado de reporting.
- La automatización de un scheduler externo para el disparo semanal y una prueba de integración con la base PostgreSQL real quedan como validaciones operativas/de despliegue, no como evidencia de esta suite aislada.
- Las pruebas generaron warnings de deprecación de adaptadores SQLite para `date`/`datetime` en Python 3.12 y un error de logging de Prefect al cerrar su servidor temporal; pytest terminó con resultado exitoso.

## Idea para recordar

Un pipeline resiliente no solo calcula: debe poder repetir una semana, explicar qué ocurrió y recuperarse sin duplicar resultados ni modificar el registro fuente. Separar extracción, transformación y reporting hace que cada responsabilidad tenga límites verificables.
