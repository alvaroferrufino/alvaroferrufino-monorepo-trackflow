"""Integration tests for AUTH-03 password endpoints."""

from datetime import timedelta
import importlib

import pytest
from passlib.hash import bcrypt

from services.api import password_reset_database as reset_db
from services.api import password_reset_service as reset_service
from services.api.auth_database import users_table
from services.api.auth_service import create_user


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    monkeypatch.setenv("TRACKFLOW_SECRET_KEY",
                       "test-only-secret-key-that-is-long-enough")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.auth as auth_routes
    import services.api.routes.users as users_routes
    import services.api.routes.profiles as profiles_routes
    import services.api.main as main
    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(auth_routes)
    importlib.reload(users_routes)
    importlib.reload(profiles_routes)
    importlib.reload(main)
    from fastapi.testclient import TestClient
    with TestClient(main.app) as test_client:
        yield test_client


"""Configure isolated reset persistence and capture outgoing email tokens."""


@pytest.fixture
def reset_setup(tmp_path, monkeypatch):
    monkeypatch.setattr(reset_db, "PASSWORD_RESET_DB_PATH",
                        tmp_path / "reset.json")
    monkeypatch.setenv("TRACKFLOW_PASSWORD_RESET_TOKEN_TTL_MINUTES", "30")
    monkeypatch.setenv("TRACKFLOW_PASSWORD_RESET_RATE_LIMIT_PER_HOUR", "2")
    monkeypatch.setenv("TRACKFLOW_RESEND_API_KEY", "test-resend-key")
    monkeypatch.setenv("TRACKFLOW_EMAIL_FROM", "TrackFlow <test@example.com>")
    monkeypatch.setenv("TRACKFLOW_FRONTEND_BASE_URL", "http://localhost:3001")
    sent = []
    monkeypatch.setattr(
        reset_service, "send_reset_email",
        lambda email, token, ttl: sent.append((email, token, ttl)),
    )
    return sent


def register_test_user(email="reset@example.com", password="secret-pass-123"):
    return create_user(email, password)


def test_forgot_password_is_generic_rate_limited_and_audited(client, reset_setup):
    sent = reset_setup
    register_test_user()

    known = client.post("/auth/forgot-password",
                        json={"email": "reset@example.com"})
    unknown = client.post("/auth/forgot-password",
                          json={"email": "missing@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert len(sent) == 1
    assert sent[0][0] == "reset@example.com" and sent[0][2] == 30

    allowed_second = client.post("/auth/forgot-password",
                                 json={"email": "reset@example.com"})
    assert allowed_second.status_code == 200
    assert len(sent) == 2
    limited = client.post("/auth/forgot-password",
                          json={"email": "reset@example.com"})
    assert limited.status_code == 200
    assert len(sent) == 2
    events = reset_db.password_audit_table().search(
        __import__("tinydb").Query().email == "reset@example.com"
    )
    assert any(event["result"] == "rate_limited" for event in events)
    assert all({"timestamp", "ip_address", "email", "user_id",
               "action", "result"} <= event.keys() for event in events)


def test_reset_password_is_one_time_and_updates_existing_hash(client, reset_setup):
    sent = reset_setup
    user = register_test_user()
    response = client.post("/auth/forgot-password",
                           json={"email": "reset@example.com"})
    assert response.status_code == 200 and len(sent) == 1
    raw_token = sent[0][1]

    reset = client.post("/auth/reset-password",
                        json={"token": raw_token, "new_password": "new-secret-456"})
    assert reset.status_code == 200
    assert bcrypt.verify(
        "new-secret-456", users_table().get(doc_id=user["id"])["hashed_password"])
    reused = client.post("/auth/reset-password",
                         json={"token": raw_token, "new_password": "another-secret-789"})
    assert reused.status_code == 400
    assert client.post(
        "/auth/login", json={"email": "reset@example.com", "password": "new-secret-456"}).status_code == 200


def test_reset_password_rejects_expired_and_unknown_tokens(client, reset_setup):
    reset_setup
    user = register_test_user()
    from services.api.password_reset_service import token_digest, utc_now

    reset_db.create_reset_token_record(
        token_hash=token_digest("expired-token"), user_id=str(user["id"]),
        email="reset@example.com", created_at=(utc_now() - timedelta(hours=2)).isoformat(),
        expires_at=(utc_now() - timedelta(hours=1)).isoformat(),
    )
    for token in ("expired-token", "unknown-token"):
        response = client.post(
            "/auth/reset-password", json={"token": token, "new_password": "new-secret-456"})
        assert response.status_code == 400


def test_change_password_requires_auth_and_checks_current_password(client, reset_setup):
    reset_setup
    register_test_user()
    unauthenticated = client.post("/auth/change-password", json={
                                  "current_password": "secret-pass-123", "new_password": "new-secret-456"})
    assert unauthenticated.status_code == 401
    login = client.post(
        "/auth/login", json={"email": "reset@example.com", "password": "secret-pass-123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    wrong = client.post("/auth/change-password", headers=headers,
                        json={"current_password": "incorrect", "new_password": "new-secret-456"})
    assert wrong.status_code == 400
    changed = client.post("/auth/change-password", headers=headers, json={
                          "current_password": "secret-pass-123", "new_password": "new-secret-456"})
    assert changed.status_code == 200
    assert client.post(
        "/auth/login", json={"email": "reset@example.com", "password": "new-secret-456"}).status_code == 200
    assert any(event["action"] ==
               "password_changed" for event in reset_db.password_audit_table().all())
