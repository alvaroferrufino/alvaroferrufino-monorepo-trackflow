# Optimización de rendimiento: caché TTL y carga diferida

**Rama:** `feature/caching-optimisation`  
**Integración:** PR #21, mergeado en `main`.

## Resultado en pocas palabras

La entrega redujo trabajo repetido en dos lecturas del backend y difirió código de interfaz que no es necesario al primer render. En FastAPI incorporó medición de duración por solicitud y una caché TTL segura para los datos seleccionados. En Next.js añadió Lazy Loading para dos componentes y memoizó el filtrado del pipeline. El alcance, las otras operaciones consideradas y los límites están descritos en [`CACHING_REPORT.md`](../CACHING_REPORT.md).

Durante el trabajo se mantuvieron intactos los once archivos locales ajenos señalados por el usuario. El commit del feature incluyó los diez archivos del proyecto autorizados; no se incorporaron esos cambios locales al PR.

## Conceptos desde cero

- **Caché:** copia temporal de un resultado para no recalcularlo o volver a buscarlo en cada petición. Como puede quedar desactualizada, hay que definir cuánto vive y cuándo se invalida.
- **TTL (time to live):** tiempo máximo que una entrada puede reutilizarse. Al vencer, la siguiente lectura vuelve a obtener el dato fuente.
- **Invalidación:** borrar entradas afectadas después de cambiar los datos originales. Es una forma de no esperar al vencimiento del TTL para mostrar escrituras propias.
- **Lazy Loading:** posponer la descarga/ejecución de un módulo hasta que realmente se necesita, reduciendo trabajo inicial a cambio de una carga en el momento de uso.
- **`useMemo`:** conservar el resultado de un cálculo entre renders mientras no cambien sus dependencias. No evita el primer cálculo y no sustituye medir si el cálculo es costoso.

## Backend: medición y datos de prueba

### Middleware `api.timing`

En `services/api/main.py`, el middleware `log_request_timing` toma el tiempo con `time.perf_counter()` antes de delegar al endpoint y registra método, ruta, código HTTP y milisegundos al terminar. Usa el logger `api.timing`. Esto da una señal de latencia por solicitud para investigar; no instrumenta por sí solo percentiles, tráfico agregado ni una línea base histórica.

### Semilla local de rendimiento

`services/api/seed_performance.py` genera datos variados de candidatos, incidencias y proveedores en TinyDB para pruebas de carga. Exige un directorio dentro del temporal del sistema y configura allí los archivos TinyDB; quita `DATABASE_URL` para no conectar a una base SQL remota. En la medición reportada se trabajó en un directorio temporal y se contaron **3.031 filas TinyDB** entre las tablas utilizadas. La semilla está pensada para un entorno desechable, no para datos de producción.

## Backend: `TTLCache`

La clase está en `services/api/response_cache.py` y expone `get_or_set(key, factory)`, `invalidate()` y `clear()`.

1. `get_or_set` busca la clave bajo un `RLock`.
2. Si existe y no expiró, registra `CACHE HIT` en `api.cache` y devuelve una copia profunda.
3. Si no existe o venció, registra `CACHE MISS`, ejecuta la función que obtiene el dato y guarda una copia profunda con su expiración.
4. `deepcopy` al guardar y al devolver evita que el llamador modifique accidentalmente el objeto conservado por la caché.
5. El reloj `monotonic` se usa para medir duración: no depende de saltos o ajustes del reloj calendario.

El `RLock` protege el diccionario de entradas frente a acceso concurrente dentro del proceso. No hace que la caché sea distribuida ni sincroniza workers distintos.

### Lecturas seleccionadas

| Endpoint                     |  TTL | Clave                                   | Por qué y cómo se invalida                                                                                                                                                                                                                           |
| ---------------------------- | ---: | --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /records`               | 15 s | `(user_id, page, limit, status, stage)` | Lista y pagina registros TinyDB, ordenándolos por fecha. Se separa por identidad de usuario y parámetros de consulta para evitar colisiones; crear/actualizar/parchear un registro o crear/eliminar una nota invalida la caché después de persistir. |
| `GET /api/incidents/summary` | 30 s | `"all"`                                 | Recalcula agregados de incidencias. La respuesta contiene conteos agregados, no filas ni identidades; crear una incidencia o cambiar su estado invalida la entrada después de la escritura.                                                          |

Las mutaciones no se cachean. Se invalida la lectura derivada afectada tras la escritura. La expiración sirve además como límite ante procesos que no hayan visto la invalidación.

## Frontend: cargar solo lo necesario

- **`CandidateForm`**, en `uis/talent-pipeline-tracker/app/page.tsx`: se importa con `next/dynamic` y se difiere hasta que la persona elige crear candidatura. Tiene sentido porque el formulario no forma parte de la primera vista del pipeline.
- **`NotesPanel`**, en `uis/talent-pipeline-tracker/app/candidates/[id]/page.tsx`: se carga dinámicamente en la vista de detalle; las notas son complementarias al contenido principal del candidato.
- **`applications`**, en `app/page.tsx`: `useMemo` conserva el resultado del filtrado de `currentResult.data` por etapa y búsqueda. El array `[currentResult, stage, query]` contiene las entradas que afectan el cálculo. Puede evitar repetir ese filtrado cuando cambian otros estados de interfaz, pero no se midió una mejora de renders ni de bytes descargados.

## Decisiones, trade-offs y alcance

- El TTL de 15 s para records busca equilibrar refrescos frecuentes y frescura de una vista operativa; la invalidación tras escrituras propias evita esperar esos 15 s. La clave incluye identidad porque los registros son datos personales.
- El summary acepta hasta 30 s de consistencia eventual para evitar recalcular agregados en cada lectura. Tras crear una incidencia o cambiar su estado, se invalida de inmediato dentro del proceso.
- La caché es **por proceso**: en despliegues con varios workers, una escritura atendida por uno no invalida automáticamente las entradas de los demás. El TTL limita esa ventana, pero si se requiere invalidación global se necesita un mecanismo compartido, por ejemplo Redis con invalidación/pub-sub.
- No se cachearon autenticación ni respuestas ligadas a sesión; tampoco lecturas puntuales con PII o stock mutable. Las razones son privacidad, coste bajo o riesgo de servir inventario obsoleto, no una regla de que toda lectura deba cachearse.
- [`CACHING_REPORT.md`](../CACHING_REPORT.md) documenta las decisiones de las **39 operaciones HTTP** consideradas, con coste/frecuencia estimados (no telemetría productiva), estabilidad, elección y motivo.
- No se afirma un speedup controlado: la medición local con TestClient incluyó una mediana de diez solicitudes mixtas y ejemplos aislados de miss/hit. No equivale a una comparación before/after repetida bajo tráfico real.

## Verificación y cierre

La verificación registrada para el PR incluyó:

- Backend: suite completa con **64 pruebas aprobadas y 12 subtests**, además de pruebas específicas para hit/miss, copias, expiración, invalidación y aislamiento de identidad.
- Frontend: **Jest, 13 pruebas en 3 suites aprobadas**, y build de producción de Next.js aprobada.
- Lint: no quedó verde; falló por `tracker-proxy-server.js`, archivo local no rastreado protegido que no se modificó como parte de esta entrega.
- GitHub: commit `d417be3` se subió en `feature/caching-optimisation` y el PR **#21** se mergeó en `main` (HEAD observado: merge `64fad51`).

Estas evidencias corresponden a las ejecuciones reportadas durante la entrega. No son una ejecución nueva en el momento de escribir esta nota.

## Aprendizajes prácticos

- Cachear menos datos pero elegirlos por coste, frecuencia, privacidad y estabilidad es más seguro que aplicar TTL indiscriminadamente.
- Una clave de caché forma parte de la frontera de aislamiento: omitir un parámetro o identidad puede mezclar respuestas.
- La invalidación hace que una escritura propia se vea antes que el vencimiento, pero su alcance debe coincidir con la topología de despliegue.
- Memoización y Lazy Loading resuelven problemas diferentes: `useMemo` reduce cálculos repetidos; `next/dynamic` difiere módulos.
- Medir latencia permite investigar, pero para atribuir una mejora hacen falta muestras repetibles y comparables.
