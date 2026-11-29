"""TinyDB persistence primitives for password reset tokens and audit events.

This module uses a separate database file by default so existing auth.json
users and profiles remain untouched. The stored reset token value must be a
cryptographic hash/reference, never the raw token sent to a user.
"""

import os
from pathlib import Path
from typing import Any

from tinydb import TinyDB

from .config import load_local_env

API_DIR = Path(__file__).resolve().parent
load_local_env()

DEFAULT_PASSWORD_RESET_DB_PATH = API_DIR / "data" / "password_reset.json"
PASSWORD_RESET_DB_PATH = Path(
    os.environ.get("TRACKFLOW_PASSWORD_RESET_DB",
                   DEFAULT_PASSWORD_RESET_DB_PATH)
).expanduser().resolve()


def get_password_reset_db() -> TinyDB:
    """Open/create the dedicated reset database without changing auth storage."""
    PASSWORD_RESET_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(PASSWORD_RESET_DB_PATH, ensure_ascii=False, indent=2)


def reset_tokens_table():
    """Return the reset-token records table."""
    return get_password_reset_db().table("tokens")


def password_audit_table():
    """Return the password-security audit events table."""
    return get_password_reset_db().table("audit")


def create_reset_token_record(
    *,
    token_hash: str,
    user_id: str,
    email: str,
    created_at: str,
    expires_at: str,
) -> int:
    """Persist token metadata; caller must pass a hash, not the raw secret."""
    return reset_tokens_table().insert(
        {
            "token_hash": token_hash,
            "user_id": user_id,
            "email": email.strip().lower(),
            "created_at": created_at,
            "expires_at": expires_at,
            "used_at": None,
            "invalidated_at": None,
            "status": "active",
        }
    )


def update_reset_token_record(token_hash: str, changes: dict[str, Any]) -> int:
    """Update matching token metadata, e.g. mark it used or invalidated."""
    from tinydb import Query

    return reset_tokens_table().update(changes, Query().token_hash == token_hash)


def create_password_audit_event(
    *,
    timestamp: str,
    ip_address: str | None,
    email: str | None,
    user_id: str | None,
    action: str,
    result: str,
) -> int:
    """Append a password-related audit event; secrets must not be supplied."""
    return password_audit_table().insert(
        {
            "timestamp": timestamp,
            "ip_address": ip_address,
            "email": email.strip().lower() if email else None,
            "user_id": user_id,
            "action": action,
            "result": result,
        }
    )
