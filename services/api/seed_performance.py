"""Seed varied, local-only TinyDB fixtures for performance baselines.

Run with environment variables pointing all TRACKFLOW_*_DB settings to a
throwaway local directory. The script refuses non-local paths.
"""
from __future__ import annotations

import argparse
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

API_DIR = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    directory = args.directory.expanduser().resolve()
    if not directory.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        parser.error("directory must be inside the system temporary directory")
    directory.mkdir(parents=True, exist_ok=True)
    for key, filename in {
        "TRACKFLOW_AUTH_DB": "auth.json",
        "TRACKFLOW_RECORDS_DB": "records.json",
        "TRACKFLOW_INCIDENTS_DB": "incidents.json",
        "TRACKFLOW_SUPPLIERS_DB": "suppliers.json",
    }.items():
        os.environ[key] = str(directory / filename)
    # Never load a configured remote SQL target during local fixture setup.
    os.environ.pop("DATABASE_URL", None)

    import sys
    sys.path.insert(0, str(API_DIR.parent.parent))
    from tinydb import Query
    from passlib.hash import bcrypt
    from services.api.auth_database import profiles_table, users_table
    from services.api.records_database import records_table
    from services.api.incidents_database import incidents_table
    from services.api.database import suppliers_table

    tables = [users_table(), profiles_table(), records_table(),
              incidents_table(), suppliers_table()]
    before = sum(len(table) for table in tables)
    now = datetime.now(timezone.utc)
    users = users_table()
    existing = users.get(Query().email == "baseline.operator@example.com")
    if existing is None:
        user_id = users.insert({"email": "baseline.operator@example.com", "hashed_password": bcrypt.hash("baseline-password-only"),
                               "role": "admin", "is_active": True, "created_at": now.isoformat()})
        users.update({"id": user_id}, doc_ids=[user_id])
        profiles_table().insert({"user_id": user_id, "name": "Baseline Operator",
                                 "phone": "+12025550100", "address": "Local baseline"})

    records = records_table()
    incidents = incidents_table()
    suppliers = suppliers_table()
    names = ["Amina Yusuf", "Mateo Ruiz", "Sofia Chen", "Noah Williams",
             "Leila Haddad", "Diego Martín", "Priya Shah", "Lucas Moreau"]
    positions = ["Data Engineer", "Product Designer",
                 "Platform Engineer", "QA Analyst", "Operations Lead"]
    stages = ["pending", "screening", "interview", "offer"]
    categories = ["delivery_delay", "damaged_package",
                  "missing_item", "billing_issue"]
    branches = ["Madrid", "Barcelona", "Valencia", "Sevilla"]
    origins = ["web", "phone", "email", "store"]
    statuses = ["open", "in_progress", "resolved"]
    for i in range(args.count):
        created = (now - timedelta(days=(i * 7) %
                   365, hours=i % 24)).isoformat()
        record_id = str(uuid4())
        records.insert({"id": record_id, "full_name": f"{names[i % len(names)]} {i // len(names) + 1}", "email": f"candidate-{i:05d}@example.test", "phone": f"+1202555{i % 10000:04d}", "position": positions[i % len(positions)], "experience_years": float(
            i % 18), "status": "received", "stage": stages[i % len(stages)], "created_at": created, "notes": [{"id": str(uuid4()), "author": "Recruiting Team", "content": f"Screening follow-up {i % 13}", "created_at": created}]})
        incident = {"id": str(uuid4()), "title": f"{categories[i % len(categories)].replace('_', ' ').title()} case {i + 1}", "description": f"Shipment review at branch {branches[i % len(branches)]}, reference {i:05d}.",
                    "category": categories[i % len(categories)], "status": statuses[i % len(statuses)], "origin": origins[i % len(origins)], "branch": branches[i % len(branches)], "created_at": created, "updated_at": created}
        incidents.insert(incident)
    if len(suppliers) == 0:
        for i in range(max(10, args.count // 20)):
            country = "USA" if i % 2 == 0 else "Spain"
            suppliers.insert({"name": f"{['Northstar', 'Iberia', 'Meridian', 'BlueOak'][i % 4]} Logistics {i + 1}", "country": country, "categories": [["carrier_last_mile"], ["packaging_materials"], ["reverse_logistics"]][i % 3], "rate_per_shipment": 3.25 + (i % 17) * 0.4,
                             "currency": "USD" if country == "USA" else "EUR", "status": "active" if i % 4 else "suspended", "service_zone": branches[i % len(branches)], "contact_email": f"dispatch{i}@example.test", "notes": f"Contract cohort {i % 5}", "updated_at": (now - timedelta(days=i * 11)).isoformat()})
    after = sum(len(table) for table in [users_table(), profiles_table(
    ), records_table(), incidents_table(), suppliers_table()])
    print(
        f"TinyDB rows before: {before}; after: {after}; added: {after - before}")
    print(f"Local fixture directory: {directory}")


if __name__ == "__main__":
    main()
