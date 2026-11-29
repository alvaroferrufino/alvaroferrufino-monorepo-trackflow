"""Tests for isolated password reset persistence."""

from datetime import datetime, timedelta, timezone

from tinydb import Query

from services.api import password_reset_database as reset_db


def test_reset_token_lifecycle_is_persisted_in_isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(reset_db, "PASSWORD_RESET_DB_PATH",
                        tmp_path / "reset.json")
    expires_at = (datetime.now(timezone.utc) +
                  timedelta(minutes=30)).isoformat()
    reset_db.create_reset_token_record(
        token_hash="sha256:example-hash",
        user_id="user-1",
        email=" USER@example.com ",
        created_at=datetime.now(timezone.utc).isoformat(),
        expires_at=expires_at,
    )

    token = reset_db.reset_tokens_table().get(
        Query().token_hash == "sha256:example-hash")
    assert token["email"] == "user@example.com"
    assert token["expires_at"] == expires_at
    assert token["used_at"] is None
    assert token["invalidated_at"] is None
    assert token["status"] == "active"

    reset_db.update_reset_token_record(
        "sha256:example-hash",
        {"used_at": datetime.now(timezone.utc).isoformat(), "status": "used"},
    )
    assert reset_db.reset_tokens_table().get(
        Query().token_hash == "sha256:example-hash")["status"] == "used"


def test_password_audit_event_keeps_required_fields(tmp_path, monkeypatch):
    monkeypatch.setattr(reset_db, "PASSWORD_RESET_DB_PATH",
                        tmp_path / "reset.json")
    timestamp = datetime.now(timezone.utc).isoformat()
    reset_db.create_password_audit_event(
        timestamp=timestamp,
        ip_address="192.0.2.10",
        email=" USER@example.com ",
        user_id="user-1",
        action="password_reset_requested",
        result="accepted",
    )

    assert reset_db.password_audit_table().all()[0] == {
        "timestamp": timestamp,
        "ip_address": "192.0.2.10",
        "email": "user@example.com",
        "user_id": "user-1",
        "action": "password_reset_requested",
        "result": "accepted",
    }
