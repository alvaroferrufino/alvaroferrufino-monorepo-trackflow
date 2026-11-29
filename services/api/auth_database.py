"""TinyDB persistence for users and their one-to-one profiles."""

import os
from pathlib import Path

from tinydb import TinyDB
from .config import load_local_env

API_DIR = Path(__file__).resolve().parent
load_local_env()

DEFAULT_AUTH_DB_PATH = API_DIR / "data" / "auth.json"
AUTH_DB_PATH = Path(os.environ.get("TRACKFLOW_AUTH_DB",
                    DEFAULT_AUTH_DB_PATH)).expanduser().resolve()


def get_auth_db() -> TinyDB:
    AUTH_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(AUTH_DB_PATH, ensure_ascii=False, indent=2)


def users_table():
    return get_auth_db().table("users")


def profiles_table():
    return get_auth_db().table("profiles")
