#!/usr/bin/env python3
"""Idempotently seed incident-manager records from the legacy CSV."""

from services.api.incidents_database import import_keys_table, incidents_table
from services.api.incident_models import Incident
from packages.shared.incidents import import_historical_csv
import argparse
import os
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


DEFAULT_CSV = ROOT / "scripts" / "incidents-trackflow.csv"


def seed(csv_path: str | Path | None = None, *, records=None, import_keys=None) -> dict[str, object]:
    path = Path(csv_path or os.environ.get(
        "TRACKFLOW_INCIDENTS_CSV", DEFAULT_CSV))
    records = records if records is not None else incidents_table()
    import_keys = import_keys if import_keys is not None else import_keys_table()

    key_entries = import_keys.all()
    keyed = {entry.get("incident_id") for entry in key_entries}
    mapped = import_historical_csv(path, existing_incident_ids=keyed)
    inserted = 0
    # source ids are separate import metadata and never become Incident fields.
    for source_id, payload in zip(mapped.source_incident_ids, mapped.incidents):
        model = Incident(**payload)
        record = model.model_dump(mode="json")
        records.insert(record)
        import_keys.insert({"incident_id": source_id, "record_id": model.id})
        inserted += 1

    invalid_reasons = {key: count for key,
                       count in mapped.errors.items() if count}
    summary = {
        "inserted": inserted,
        "invalid_rows": mapped.invalid_rows,
        "duplicate_rows": mapped.duplicate_rows,
        "invalid_reasons": invalid_reasons,
        "total_records": len(records),
    }
    print(
        f"Seed de incidencias: {inserted} insertadas; "
        f"{mapped.invalid_rows} inválidas/descartadas; "
        f"{mapped.duplicate_rows} duplicadas omitidas."
    )
    if invalid_reasons:
        print("Motivos: " +
              ", ".join(f"{key}={value}" for key, value in invalid_reasons.items()))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv", nargs="?", help="Ruta del CSV (o TRACKFLOW_INCIDENTS_CSV)")
    args = parser.parse_args()
    try:
        seed(args.csv)
    except (OSError, UnicodeError, ValueError):
        print("No se pudo completar el seed. Comprueba el CSV y los permisos de almacenamiento.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
