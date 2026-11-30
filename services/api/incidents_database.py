"""Isolated TinyDB persistence for incident-manager records."""

import os
from pathlib import Path
from tinydb import TinyDB

API_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = API_DIR / "data" / "incidents.json"
DB_PATH = Path(os.environ.get("TRACKFLOW_INCIDENTS_DB",
               DEFAULT_DB_PATH)).expanduser().resolve()


def get_db() -> TinyDB:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH, ensure_ascii=False, indent=2)


def incidents_table():
    return get_db().table("incidents")


def import_keys_table():
    return get_db().table("incident_import_keys")
