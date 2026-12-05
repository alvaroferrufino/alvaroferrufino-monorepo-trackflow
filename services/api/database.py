"""TinyDB supplier storage and per-request SQLModel sessions."""

import os
from collections.abc import Generator
from pathlib import Path

from sqlmodel import Session, create_engine
from tinydb import TinyDB, Query, where
from .config import load_local_env

load_local_env()

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "suppliers.json"
DB_PATH = Path(os.environ.get("TRACKFLOW_SUPPLIERS_DB", DEFAULT_DB_PATH))

DATABASE_URL = os.environ.get("DATABASE_URL")
engine = None
if DATABASE_URL:
    if "pooler.supabase.com" not in DATABASE_URL:
        raise ValueError(
            "DATABASE_URL must use the Supabase Transaction pooler host")
    if ":6543" not in DATABASE_URL:
        raise ValueError(
            "DATABASE_URL must use the Supabase Transaction pooler port 6543")
    # Supabase Transaction pooler requires SQLAlchemy's psycopg2 driver.
    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        prefix = "postgresql://" if DATABASE_URL.startswith(
            "postgresql://") else "postgres://"
        DATABASE_URL = DATABASE_URL.replace(
            prefix, "postgresql+psycopg2://", 1)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def get_tinydb() -> TinyDB:
    """Open the configured on-disk database without resetting its contents."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH, ensure_ascii=False, indent=2)


def get_db() -> Generator[Session, None, None]:
    """Yield one SQLModel session per request and always close it."""
    if engine is None:
        raise RuntimeError(
            "DATABASE_URL is not configured; set the Supabase Transaction pooler URI")
    with Session(engine) as session:
        yield session


get_session = get_db


def suppliers_table():
    """Return the persistent suppliers table."""
    return get_tinydb().table("suppliers")


def supplier_query() -> Query:
    return Query()


def close_db() -> None:
    """Compatibility hook for tests and application shutdown."""
    # TinyDB handles are short-lived; callers retain no open global handle.
    return None
