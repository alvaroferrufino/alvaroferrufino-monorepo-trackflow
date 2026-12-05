"""Inventory API tests use isolated SQLite and TinyDB files only."""

import importlib
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select

from services.api.inventory_models import SKU, StockEntry, StockExit


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    monkeypatch.setenv("TRACKFLOW_SECRET_KEY",
                       "inventory-tests-secret-key-long-enough")
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.inventory as inventory
    import services.api.main as main
    import services.api.database as database

    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(database)
    importlib.reload(inventory)
    importlib.reload(main)

    test_engine = create_engine(f"sqlite:///{tmp_path / 'inventory.db'}")
    SQLModel.metadata.create_all(test_engine)

    def test_session() -> Generator[Session, None, None]:
        with Session(test_engine) as session:
            yield session

    # Prevent tests from contacting the configured Supabase instance.
    main.engine = None
    main.app.dependency_overrides[database.get_db] = test_session
    from services.api.auth_service import create_user
    from services.api.auth_models import UserRole
    from services.api.auth import create_access_token

    user = create_user("inventory@example.com",
                       "secret-pass-123", UserRole.USER)
    main.app.state.inventory_test_engine = test_engine
    main.app.state.inventory_test_user_uuid = str(user["id"])
    with TestClient(main.app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {create_access_token(user['id'])}"
        yield test_client
    main.app.dependency_overrides.clear()
    test_engine.dispose()


def test_briefing_seed_is_idempotent_and_visible_by_warehouse(client):
    from services.api.seed_inventory import seed_inventory

    engine = client.app.state.inventory_test_engine
    user_uuid = client.app.state.inventory_test_user_uuid
    with Session(engine) as session:
        first_stocks = seed_inventory(session, user_uuid)
        sku_count = len(session.exec(select(SKU)).all())
        entry_count = len(session.exec(select(StockEntry)).all())
        exit_count = len(session.exec(select(StockExit)).all())

    with Session(engine) as session:
        second_stocks = seed_inventory(session, user_uuid)
        assert len(session.exec(select(SKU)).all()) == sku_count == 6
        assert len(session.exec(select(StockEntry)).all()) == entry_count == 5
        assert len(session.exec(select(StockExit)).all()) == exit_count == 4
        assert all(
            movement.user_uuid == user_uuid
            for movement in session.exec(select(StockEntry)).all()
            + session.exec(select(StockExit)).all()
        )

    expected_stocks = {
        "CLT-SNK-W-42": 30,
        "CLT-SNK-W-42-Z": 13,
        "TEC-EAR-001": 9,
        "CSM-SRM-030": 12,
        "CLT-CHN-N-32": 0,
        "TEC-CHG-065": 0,
    }
    assert first_stocks == second_stocks == expected_stocks

    response = client.get("/inventory/products")
    assert response.status_code == 200
    assert {
        item["sku"]: (item["warehouse"], item["current_stock"])
        for item in response.json()
    } == {
        "CLT-SNK-W-42": ("LA", 30),
        "CLT-SNK-W-42-Z": ("ZGZ", 13),
        "TEC-EAR-001": ("LA", 9),
        "CSM-SRM-030": ("ZGZ", 12),
        "CLT-CHN-N-32": ("LA", 0),
        "TEC-CHG-065": ("ZGZ", 0),
    }


def sku_payload(**changes):
    return {
        "name": "Classic sneaker", "sku": "CLT-SNK-W-42",
        "client_name": "PureStep", "category": "fashion", "warehouse": "LA",
        **changes,
    }


def test_inventory_crud_and_warehouse_scoped_stock(client):
    created = client.post("/inventory/products", json=sku_payload())
    assert created.status_code == 201
    sku_id = created.json()["id"]
    assert created.json()["current_stock"] == 0

    for quantity, reference in [(12, "PO-2024-0098"), (8, "GR-LA-0234")]:
        response = client.post("/inventory/orders/inbound", json={
            "sku_id": sku_id, "quantity": quantity, "reference": reference,
            "warehouse": "LA",
        })
        assert response.status_code == 201
        assert response.json()["warehouse"] == "LA"

    other_warehouse = client.post("/inventory/products", json=sku_payload(
        sku="CLT-SNK-W-42-Z", warehouse="ZGZ")).json()
    inbound_zgz = client.post("/inventory/orders/inbound", json={
        "sku_id": other_warehouse["id"], "quantity": 15,
        "reference": "GR-ZGZ-011", "warehouse": "ZGZ",
    })
    assert inbound_zgz.status_code == 201

    dispatch = client.post("/inventory/orders/outbound", json={
        "sku_id": sku_id, "quantity": 5, "exit_type": "dispatch",
        "tracking_number": "1Z999AA10123456784", "warehouse": "LA",
    })
    assert dispatch.status_code == 201
    assert dispatch.json()["user_uuid"]

    stock = {item["warehouse"]: item["current_stock"]
             for item in client.get("/inventory/products").json()}
    assert stock == {"LA": 15, "ZGZ": 15}
    assert client.get(
        f"/inventory/products/{sku_id}").json()["current_stock"] == 15
    assert len(client.get("/inventory/orders").json()) == 4


def test_inventory_reads_are_public_and_sku_reads_return_404(client):
    created = client.post("/inventory/products", json=sku_payload())
    assert created.status_code == 201
    client.headers.pop("Authorization")
    assert client.get("/inventory/products").status_code == 200
    assert client.get(
        f"/inventory/products/{created.json()['id']}").status_code == 200
    assert client.get("/inventory/products/999999").status_code == 404
    assert client.get("/inventory/orders").status_code == 200


def test_inventory_validates_warehouse_category_and_positive_quantity(client):
    invalid_sku = client.post("/inventory/products",
                              json=sku_payload(warehouse="NYC"))
    assert invalid_sku.status_code == 422
    invalid_category = client.post(
        "/inventory/products", json=sku_payload(category="toys"))
    assert invalid_category.status_code == 422

    sku_id = client.post("/inventory/products",
                         json=sku_payload()).json()["id"]
    invalid_entry = client.post("/inventory/orders/inbound", json={
        "sku_id": sku_id, "quantity": 0, "reference": "PO-0", "warehouse": "LA",
    })
    assert invalid_entry.status_code == 422
    mismatched_warehouse = client.post("/inventory/orders/inbound", json={
        "sku_id": sku_id, "quantity": 3, "reference": "PO-WRONG", "warehouse": "ZGZ",
    })
    assert mismatched_warehouse.status_code == 404
    assert client.get(
        f"/inventory/products/{sku_id}").json()["current_stock"] == 0


def test_exit_at_available_stock_and_loss_decrease_stock(client):
    sku_id = client.post("/inventory/products",
                         json=sku_payload()).json()["id"]
    assert client.post("/inventory/orders/inbound", json={
        "sku_id": sku_id, "quantity": 6, "reference": "GR-LA-1", "warehouse": "LA",
    }).status_code == 201
    exit_response = client.post("/inventory/orders/outbound", json={
        "sku_id": sku_id, "quantity": 6, "exit_type": "loss", "tracking_number": None,
        "warehouse": "LA",
    })
    assert exit_response.status_code == 201
    assert exit_response.json()["tracking_number"] is None
    assert client.get(
        f"/inventory/products/{sku_id}").json()["current_stock"] == 0


def test_inventory_writes_require_authentication(client):
    client.headers.pop("Authorization")
    assert client.post("/inventory/products",
                       json=sku_payload()).status_code == 401


def test_rejects_invalid_outbound_and_tracking_rules(client):
    sku_id = client.post("/inventory/products",
                         json=sku_payload()).json()["id"]
    assert client.post("/inventory/orders/outbound", json={
        "sku_id": sku_id, "quantity": 1, "exit_type": "dispatch", "warehouse": "LA",
    }).status_code == 422
    assert client.post("/inventory/orders/outbound", json={
        "sku_id": sku_id, "quantity": 1, "exit_type": "loss",
        "tracking_number": "not-allowed", "warehouse": "LA",
    }).status_code == 422
    response = client.post("/inventory/orders/outbound", json={
        "sku_id": sku_id, "quantity": 4, "exit_type": "loss", "warehouse": "LA",
    })
    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Insufficient stock for SKU 'CLT-SNK-W-42'. Available: 0, requested: 4."
    )
