# Diseño del Pipeline de Desempeño de Negocio — Hito 23, Parte 1

**Rama:** `feat/hito-23-performance-pipeline`  
**Alcance:** diseño documental; no incluye la implementación del pipeline.

## Resultado concreto

Se diseñó `data/pipelines/PIPELINE_DESIGN.md`, un plano para producir el **Weekly Warehouse & Client Performance Report**: un resumen semanal de actividad por almacén y cliente. Este informe responde preguntas de negocio; no es lo mismo que `GET /telemetry/report`, que presenta agregados técnicos sobre telemetría. El diseño no afirma que el nuevo pipeline o sus endpoints estén ya implementados.

El informe está pensado para Thomas (CEO) y Ana (Head of Warehouse Operations), con datos de la semana cerrada disponibles los lunes en UTC. La frecuencia de eventos de umbral de stock puede servir además como alerta temprana para que Miguel atienda posibles stockouts antes de que afecten al cliente.

## Cómo se moverían los datos

1. **Leer:** el pipeline consulta `public.telemetry_events` sin modificarla. La tabla almacena las propiedades del evento dentro de `tags`; según el tipo de evento, pueden encontrarse allí `quantity`, `quantity_delta`, `system_quantity`, `client_id` y `warehouse`.
2. **Transformar:** se asigna cada evento a su semana ISO según la fecha y hora UTC. Luego se agrupa por semana, almacén (`los_angeles` o `zaragoza`) y cliente. Cada fila corresponde a un solo cliente; no hay dimensión de moneda.
3. **Guardar:** los resultados se escriben en tablas del esquema separado `reporting`, no en la tabla de telemetría. La fila semanal reúne volumen de entrada, pedidos de salida, eventos de stock bajo y discrepancias.

Los cuatro indicadores planeados son volumen de entrada (**Inbound Volume**), pedidos procesados (**Outbound Throughput**), frecuencia de avisos de stock bajo (**Stockout Frequency**) y tasa de discrepancias (**Discrepancy Rate**). Se calculan con `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered` e `inventory_discrepancy_detected`.

## Conceptos importantes, explicados desde cero

- **Idempotencia:** significa que repetir una operación no crea resultados duplicados. El diseño usa `upsert` —actualizar la fila si existe o insertarla si falta— con la clave `(warehouse, client_id, week_start)`. Así, repetir el cálculo de la misma semana reemplaza el resultado de esa combinación en vez de duplicarlo.
- **Trazabilidad:** cada ejecución del pipeline tendría un `run_id` único para vincular su estado, resultados y registros de auditoría. El sobre de telemetría puede traer `requestId`, pero `public.telemetry_events` no lo persiste. Por eso el diseño propone conservar la correlación de la solicitud en los registros de ingesta y usar `run_id` para seguir el trabajo del pipeline; no se debe esperar encontrar `requestId` consultando la tabla de eventos.
- **Observabilidad:** consiste en poder entender si el proceso funciona. “Silencio” puede significar que todavía no llegaron eventos nuevos; “ausencia real” significa que una consulta terminó correctamente y confirmó que no había eventos de los tipos buscados. No son la misma situación. También se observarían duración, cantidades leídas y escritas, fallos y cambios inesperados de volumen.
- **Resiliencia y concurrencia:** ante una caída de la base, se guarda el punto de avance (checkpoint) cuando sea posible y luego se vuelve a procesar la semana completa para reconciliar el resultado. Los eventos que llegan tarde se incorporan recalculando la semana a la que pertenece su fecha. Un `advisory lock` (bloqueo coordinado por la base de datos) evitaría que el cron del lunes y una ejecución manual escriban al mismo tiempo. `Idempotency-Key` ayudaría a reconocer reintentos de la misma petición manual; es una protección adicional y no sustituye la clave única del `upsert`.
- **Prefect, más adelante:** el flow sería el recorrido completo del pipeline; sus tasks serían pasos separados para extraer, validar y transformar, y cargar resultados. Los blocks guardarían configuración y credenciales fuera del código. Es un mapeo futuro, no orquestación implementada en esta parte.

## Qué quedó fuera de esta parte

Esta entrega define el diseño, no añade código de orquestación ni implementa el flow, sus tasks o sus subflows. Los subflows corresponden a la Parte 3. Tampoco cambia `services/telemetry/analysis.py`, las rutas de telemetría ni `GET /telemetry/report`: el reporte técnico existente permanece separado del futuro reporte de negocio.

## Idea para recordar

La telemetría registra eventos; el pipeline los convierte en indicadores útiles para decidir. Mantener el origen de solo lectura, separar los datos de reporte y poder repetir cálculos sin duplicados ayuda a que los resultados sean explicables y recuperables.
