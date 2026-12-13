import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRACKFLOW_SUPPLIERS_DB",
                       str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("TRACKFLOW_SECRET_KEY",
                       "test-only-secret-key-that-is-long-enough")
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    import services.api.database as database
    import services.api.routes.suppliers as suppliers
    import services.api.main as main
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.auth as auth_routes
    import services.api.routes.users as users_routes
    import services.api.routes.profiles as profiles_routes
    importlib.reload(database)
    importlib.reload(suppliers)
    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(auth_routes)
    importlib.reload(users_routes)
    importlib.reload(profiles_routes)
    importlib.reload(main)
    from services.api.auth_service import create_user
    from services.api.auth_models import UserRole
    from services.api.auth import create_access_token
    user = create_user("supplier-test@example.com",
                       "secret-pass-123", UserRole.USER)
    doc_id = user["id"]
    with TestClient(main.app) as test_client:
        test_client.headers.update(
            {"Authorization": f"Bearer {create_access_token(doc_id)}"})
        yield test_client


def payload(**changes):
    data = {
        "name": "Test Carrier", "country": "USA", "categories": ["carrier_last_mile"],
        "rate_per_shipment": 5.5, "currency": "USD", "status": "active",
        "contact_email": "carrier@example.com", "address": "100 Main Street", "phone": "+1 555 0100",
    }
    return {**data, **changes}


def test_create_filter_update_and_delete(client):
    created = client.post("/suppliers", json=payload())
    assert created.status_code == 201
    supplier = created.json()
    assert supplier["updated_at"]
    assert client.get(
        "/suppliers?country=USA&category=carrier_last_mile").json() == [supplier]
    changed = client.patch(
        f"/suppliers/{supplier['id']}/rate", json={"rate_per_shipment": 8.25})
    assert changed.status_code == 200
    assert changed.json()["rate_per_shipment"] == 8.25
    assert client.patch(f"/suppliers/{supplier['id']}/status", json={
                        "status": "suspended"}).json()["status"] == "suspended"
    edited = client.put(f"/suppliers/{supplier['id']}", json=payload(
        name="Updated Carrier", address="200 Main Street"))
    assert edited.status_code == 200
    assert edited.json()["name"] == "Updated Carrier"
    assert edited.json()["address"] == "200 Main Street"
    assert client.delete(f"/suppliers/{supplier['id']}").status_code == 204
    assert client.get(f"/suppliers/{supplier['id']}").status_code == 404


def test_supplier_creation_emits_minimized_event(client, monkeypatch):
    from services.api.routes import suppliers as supplier_routes
    captured = []
    monkeypatch.setattr(supplier_routes, "publish_event",
                        lambda event_type, properties: captured.append((event_type, properties)))
    created = client.post(
        "/suppliers", json=payload(contact_email="private@example.com"))
    assert created.status_code == 201
    event_type, properties = captured[0]
    assert event_type == "supplier_record_created"
    assert properties == {
        "supplier_id": str(created.json()["id"]),
        "country": "USA",
        "category": "carrier_last_mile",
        "status": "active",
    }


@pytest.mark.parametrize("changes", [
    {"currency": "EU"}, {"rate_per_shipment": 0}, {"categories": []},
    {"categories": ["invalid_category"]}, {
        "updated_at": "2020-01-01T00:00:00Z"},
])
def test_rejects_invalid_create_payload(client, changes):
    assert client.post("/suppliers", json=payload(**changes)
                       ).status_code == 422


def test_supplier_filter_no_match_and_missing_updates(client):
    client.post("/suppliers", json=payload())
    assert client.get("/suppliers?country=Spain").json() == []
    assert client.get("/suppliers?category=packaging_materials").json() == []
    assert client.patch("/suppliers/999/rate", json={
        "rate_per_shipment": 4.0
    }).status_code == 404


def test_list_legacy_empty_email_is_returned_without_server_error(client):
    from services.api.database import suppliers_table

    legacy_id = suppliers_table().insert({
        **payload(contact_email=""),
        "updated_at": "2025-01-01T00:00:00+00:00",
    })

    response = client.get("/suppliers")

    assert response.status_code == 200
    legacy = next(item for item in response.json() if item["id"] == legacy_id)
    assert legacy["contact_email"] == "pendiente@example.invalid"
    assert suppliers_table().get(doc_id=legacy_id)["contact_email"] == ""
    assert client.patch("/suppliers/999/status", json={
        "status": "suspended"
    }).status_code == 404


def test_supplier_writes_require_auth(client):
    from services.api.main import app

    with TestClient(app) as anonymous_client:
        response = anonymous_client.post("/suppliers", json=payload())
    assert response.status_code == 401


def test_supplier_update_requires_auth(client):
    from services.api.main import app
    supplier = client.post("/suppliers", json=payload()).json()
    with TestClient(app) as anonymous_client:
        response = anonymous_client.put(
            f"/suppliers/{supplier['id']}", json=payload(name="Anonymous"))
    assert response.status_code == 401
