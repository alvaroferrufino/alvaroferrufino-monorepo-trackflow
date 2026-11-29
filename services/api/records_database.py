"""Persistent TinyDB storage for candidate records and their notes."""

import os
from pathlib import Path

from tinydb import TinyDB
from .config import load_local_env

API_DIR = Path(__file__).resolve().parent
load_local_env()

DEFAULT_DB_PATH = API_DIR / "data" / "records.json"
DB_PATH = Path(os.environ.get("TRACKFLOW_RECORDS_DB",
               DEFAULT_DB_PATH)).expanduser().resolve()


def records_table():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH, ensure_ascii=False, indent=2).table("records")


def close_db() -> None:
    """Compatibility hook; TinyDB handles are short-lived."""
