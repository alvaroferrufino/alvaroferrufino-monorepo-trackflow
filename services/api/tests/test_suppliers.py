import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRACKFLOW_SUPPLIERS_DB",
                       str(tmp_path / "suppliers.json"))
    import services.api.database as database
    import services.api.routes.suppliers as suppliers
    import services.api.main as main
    importlib.reload(database)
    importlib.reload(suppliers)
    importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client


def payload(**changes):
    data = {
        "name": "Test Carrier", "country": "USA", "categories": ["carrier_last_mile"],
        "rate_per_shipment": 5.5, "currency": "USD", "status": "active",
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
    assert client.delete(f"/suppliers/{supplier['id']}").status_code == 204
    assert client.get(f"/suppliers/{supplier['id']}").status_code == 404


@pytest.mark.parametrize("changes", [
    {"currency": "EUR"}, {"rate_per_shipment": 0}, {"categories": []},
    {"categories": ["invalid_category"]}, {
        "updated_at": "2020-01-01T00:00:00Z"},
])
def test_rejects_invalid_create_payload(client, changes):
    assert client.post("/suppliers", json=payload(**changes)
                       ).status_code == 422
