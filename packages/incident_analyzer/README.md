# Analizador compartido de incidencias

Biblioteca Python sin dependencias externas para analizar las incidencias de TrackFlow desde la CLI y, en el futuro, desde la API. Requiere Python 3.10 o posterior.

Desde la raíz del monorepo, analiza el dataset de referencia:

```sh
python scripts/analyze.py scripts/incidents-trackflow.csv
```

El parser exige las 11 columnas definidas en `incidents-analysis/trackflow-BRIEFING.md`.
Valida país, carrier por país, categoría, tracking, descripción, email (solo para
validación), estado y puntuación. Los correos nunca se guardan en los objetos
resultantes, se imprimen ni se exportan. La exportación contiene únicamente métricas
agregadas, una fila por métrica.

Uso desde Python:

```python
from packages.incident_analyzer.parser import parse_incidents
from packages.incident_analyzer.metrics import calculate_metrics
from packages.incident_analyzer.exporter import export_metrics

metrics = calculate_metrics(parse_incidents("scripts/incidents-trackflow.csv"))
export_metrics(metrics, "results.csv")
```

`parse_incidents` devuelve incidencias válidas y recuentos agregados por regla; `calculate_metrics` calcula totales, distribución por país, categoría, estado y satisfacción de cerrados. `export_metrics` crea un CSV nuevo sin sobrescribir uno existente. La fuente normativa del contrato y resultados esperados es [el briefing](../../incidents-analysis/trackflow-BRIEFING.md).

Pruebas: `python -m unittest discover -s packages/incident_analyzer/tests -v`.
