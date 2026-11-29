"""Persistent TinyDB storage for TrackFlow suppliers."""

import os
from pathlib import Path

from tinydb import TinyDB, Query, where

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "suppliers.json"
DB_PATH = Path(os.environ.get("TRACKFLOW_SUPPLIERS_DB", DEFAULT_DB_PATH))


def get_db() -> TinyDB:
    """Open the configured on-disk database without resetting its contents."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH, ensure_ascii=False, indent=2)


def suppliers_table():
    """Return the persistent suppliers table."""
    return get_db().table("suppliers")


def supplier_query() -> Query:
    return Query()


def close_db() -> None:
    """Compatibility hook for tests and application shutdown."""
    # TinyDB handles are short-lived; callers retain no open global handle.
    return None
