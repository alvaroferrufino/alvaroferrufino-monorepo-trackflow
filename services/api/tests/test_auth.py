import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    monkeypatch.setenv("TRACKFLOW_SUPPLIERS_DB",
                       str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("TRACKFLOW_SECRET_KEY",
                       "test-only-secret-key-that-is-long-enough")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    import importlib
    import services.api.database as database
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.auth as auth_routes
    import services.api.routes.users as users_routes
    import services.api.routes.profiles as profiles_routes
    import services.api.main as main
    # ``database`` may have been imported before this fixture set the env var.
    # Patch the resolved path too, so this test can never write repository data.
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "suppliers.json")
    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(auth_routes)
    importlib.reload(users_routes)
    importlib.reload(profiles_routes)
    importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client


def register(client, email="user@example.com", **extra):
    response = client.post(
        "/users", json={"email": email, "password": "secret-pass-123", **extra})
    assert response.status_code == 201, response.text
    return response.json()


def token_for(client, email="user@example.com"):
    response = client.post(
        "/auth/login", json={"email": email, "password": "secret-pass-123"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_registration_login_me_profile_crud(client):
    user = register(client, name="Test User", phone="+1 555", address="LA")
    assert user["role"] == "user"
    assert "hashed_password" not in user
    token = token_for(client)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get(
        "/auth/me", headers=headers).json()["profile"]["name"] == "Test User"
    assert client.get(
        "/profiles/me", headers=headers).json()["phone"] == "+1 555"
    updated = client.put("/profiles/me", headers=headers,
                         json={"name": "Updated"})
    assert updated.json()["name"] == "Updated"
    assert client.put(f"/users/{user['id']}", headers=headers,
                      json={"name": "Self updated"}).json()["id"] == user["id"]
    assert client.delete(
        f"/users/{user['id']}", headers=headers).status_code == 204
    assert client.get("/profiles/me", headers=headers).status_code == 401


def test_login_emits_coarse_auth_events_without_identity(monkeypatch, client):
    from services.api.routes import auth as auth_routes

    emitted = []
    monkeypatch.setattr(auth_routes, "publish_event",
                        lambda event_type, properties, user_id=None:
                        emitted.append((event_type, properties, user_id)))
    user = register(client)
    assert client.post("/auth/login", json={
        "email": "user@example.com", "password": "wrong-password",
    }).status_code == 401
    assert client.post("/auth/login", json={
        "email": "user@example.com", "password": "secret-pass-123",
    }).status_code == 200

    assert [event[0] for event in emitted] == [
        "login_failed", "login_succeeded"]
    assert emitted[0][1] == {
        "auth_method": "password", "reason_code": "invalid_credentials",
        "outcome": "failure",
    }
    assert emitted[1][1] == {
        "auth_method": "password", "outcome": "success", "actor_role": "user",
    }
    assert emitted[0][2] is None
    assert emitted[1][2] == str(user["id"])


def test_login_failed_telemetry_is_rate_limited_without_changing_auth(monkeypatch, client):
    from services.api.routes import auth as auth_routes

    emitted = []
    now = [100.0]
    monkeypatch.setattr(auth_routes, "monotonic", lambda: now[0])
    monkeypatch.setattr(auth_routes, "_last_login_failure_telemetry_at", 0.0)
    monkeypatch.setattr(auth_routes, "publish_event",
                        lambda *args, **kwargs: emitted.append(args))
    failures = [client.post("/auth/login", json={
        "email": f"unknown-{index}@example.com", "password": "wrong",
    }) for index in range(3)]
    assert [response.status_code for response in failures] == [401, 401, 401]
    assert len(emitted) == 1

    now[0] += auth_routes._LOGIN_FAILURE_TELEMETRY_WINDOW_SECONDS
    response = client.post("/auth/login", json={
        "email": "another@example.com", "password": "wrong",
    })
    assert response.status_code == 401
    assert len(emitted) == 2


def test_authentication_failures_and_expired_token(client):
    register(client)
    assert client.get("/auth/me").status_code == 401
    assert client.get(
        "/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401
    expired = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         os.environ["TRACKFLOW_SECRET_KEY"], algorithm="HS256")
    assert client.get(
        "/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    assert client.post(
        "/auth/login", json={"email": "user@example.com", "password": "wrong-password"}).status_code == 401


def test_login_unknown_inactive_and_empty_credentials(client):
    register(client)
    from services.api.auth_database import users_table
    from tinydb import Query

    users_table().update({"is_active": False},
                         Query().email == "user@example.com")
    inactive = client.post("/auth/login", json={
        "email": "user@example.com", "password": "secret-pass-123"})
    missing = client.post("/auth/login", json={
        "email": "missing@example.com", "password": "secret-pass-123"})
    empty_password = client.post("/auth/login", json={
        "email": "user@example.com", "password": ""})

    assert inactive.status_code == missing.status_code == 401
    assert inactive.json() == missing.json()
    assert empty_password.status_code in {401, 422}


def test_auth_identity_and_profile_update_limits(client):
    register(client, name="Recruiter",
             phone="+34910000000", address="Zaragoza")
    headers = {"Authorization": f"Bearer {token_for(client)}"}

    me = client.get("/auth/me", headers=headers)
    profile = client.get("/profiles/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"
    assert me.json()["profile"]["name"] == "Recruiter"
    assert profile.status_code == 200

    # An empty update is a valid no-op; explicit null clears optional contact data.
    unchanged = client.put("/profiles/me", headers=headers, json={})
    cleared = client.put("/profiles/me", headers=headers, json={"phone": None})
    assert unchanged.status_code == cleared.status_code == 200
    assert cleared.json()["phone"] is None
    assert client.get("/profiles/me").status_code == 401


def test_change_password_accepts_same_current_password(client):
    register(client)
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    response = client.post("/auth/change-password", headers=headers, json={
        "current_password": "secret-pass-123",
        "new_password": "secret-pass-123",
    })

    assert response.status_code == 200
    assert client.post("/auth/login", json={
        "email": "user@example.com", "password": "secret-pass-123"}).status_code == 200


def test_login_rejects_malformed_email_and_profile_requires_auth(client):
    malformed = client.post("/auth/login", json={
        "email": "not-an-email", "password": "secret-pass-123"})
    assert malformed.status_code == 422
    assert client.put(
        "/profiles/me", json={"name": "Unauthenticated"}).status_code == 401


def test_user_access_control_and_admin_role_changes(client):
    first = register(client)
    register(client, "other@example.com")
    first_headers = {"Authorization": f"Bearer {token_for(client)}"}
    assert client.get("/users").status_code == 401
    assert client.get("/users", headers=first_headers).status_code == 403
    assert client.get("/users/2", headers=first_headers).status_code == 403
    assert client.put("/users/2", headers=first_headers,
                      json={"name": "No"}).status_code == 403
    assert client.put(f"/users/{first['id']}", headers=first_headers,
                      json={"role": "admin"}).status_code == 403
    # Bootstrap an admin directly in TinyDB for admin-only behavior tests.
    from services.api.auth_service import update_user
    update_user(first["id"], {"role": "admin"})
    admin_headers = {"Authorization": f"Bearer {token_for(client)}"}
    assert client.get("/users", headers=admin_headers).status_code == 200
    assert client.put("/users/2", headers=admin_headers,
                      json={"email": "changed@example.com", "role": "manager"}).status_code == 200
    assert client.delete("/users/2", headers=admin_headers).status_code == 204


def test_invalid_role_rejected(client):
    user = register(client)
    from services.api.auth_service import update_user
    update_user(user["id"], {"role": "admin"})
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    response = client.put(f"/users/{user['id']}", headers=headers,
                          json={"role": "superuser"})
    assert response.status_code == 422


@pytest.mark.parametrize("method,path,payload", [
    ("post", "/suppliers", {"name": "Carrier", "country": "USA", "categories": [
     "carrier_last_mile"], "rate_per_shipment": 5, "currency": "USD", "status": "active", "contact_email": "c@example.com", "address": "100 Main St", "phone": "+1 555 0100"}),
    ("patch", "/suppliers/1/rate", {"rate_per_shipment": 6}),
    ("patch", "/suppliers/1/status", {"status": "suspended"}),
    ("delete", "/suppliers/1", None),
    ("post", "/api/incidents/analyze", None),
    ("get", "/api/incidents/results/export", None),
])
def test_six_existing_routes_require_auth(client, method, path, payload):
    request = getattr(client, method)
    user = register(client)
    from services.api.auth_service import update_user
    update_user(user["id"], {"role": "admin"})
    headers = {"Authorization": f"Bearer {token_for(client)}"}

    def call(headers=None):
        if method == "post" and path.endswith("analyze"):
            return request(path, headers=headers,
                           files={"file": ("test.csv", b"data", "text/csv")})
        if payload is not None:
            return request(path, headers=headers, json=payload)
        return request(path, headers=headers)

    assert call().status_code == 401
    response = call(headers)
    assert response.status_code != 401
    assert response.status_code < 500, response.text
