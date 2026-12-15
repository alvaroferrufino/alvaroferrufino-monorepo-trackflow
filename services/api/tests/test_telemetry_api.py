"""Tests for validated and durable telemetry intake."""

import importlib
import json
from collections.abc import Generator
from pathlib import Path

import pytest
from sqlalchemy import event as sqlalchemy_event, text
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select


@pytest.fixture
def telemetry_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    monkeypatch.setenv("TRACKFLOW_SUPPLIERS_DB",
                       str(tmp_path / "suppliers.json"))
    monkeypatch.setenv(
        "TRACKFLOW_SECRET_KEY", "test-only-secret-key-that-is-long-enough")
    import services.api.database as database
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.auth as auth_routes
    import services.api.routes.users as users_routes
    import services.api.routes.profiles as profiles_routes
    import services.api.main as main
    from services.api.telemetry_models import TelemetryOutbox

    test_engine = create_engine(f"sqlite:///{tmp_path / 'telemetry.db'}")
    SQLModel.metadata.create_all(test_engine)
    with test_engine.begin() as connection:
        connection.exec_driver_sql("""
            CREATE TABLE telemetry_events (
                event_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                service TEXT NOT NULL DEFAULT 'trackflow-api',
                schema_version TEXT NOT NULL,
                session_id TEXT,
                user_id TEXT,
                tags TEXT NOT NULL
            )
        """)
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "suppliers.json")
    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(auth_routes)
    importlib.reload(users_routes)
    importlib.reload(profiles_routes)
    main = importlib.reload(main)
    database.engine = test_engine
    main.engine = None

    def session_dependency() -> Generator[Session, None, None]:
        with Session(test_engine) as session:
            yield session

    database.get_db = session_dependency
    with TestClient(main.app) as test_client:
        yield test_client
    test_engine.dispose()


def _event(**overrides):
    event = {
        "eventId": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
        "timestamp": "2026-12-13T12:30:00Z",
        "sessionId": None,
        "userId": None,
        "event_type": "session_expired",
        "schemaVersion": "1.0",
        "requestId": None,
        "properties": {"reason": "token_expired"},
    }
    event.update(overrides)
    return event


def test_receive_all_valid_telemetry_events(telemetry_client):
    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [
            _event(),
            _event(eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
        ]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 2, "rejected": 0}
    from services.api import database

    with database.engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT event_id, event_type, service, schema_version,
                   session_id, user_id, tags
            FROM telemetry_events
            ORDER BY event_id
        """)).mappings().all()
    assert len(rows) == 2
    assert rows[0]["event_id"] == "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    assert rows[0]["event_type"] == "session_expired"
    assert rows[0]["service"] == "trackflow-api"
    assert rows[0]["schema_version"] == "1.0"
    assert rows[0]["session_id"] is None
    assert rows[0]["user_id"] is None
    assert json.loads(rows[0]["tags"]) == {"reason": "token_expired"}


def test_products_page_inventory_list_event_accepts_null_dimensions(telemetry_client):
    """Match the exact envelope and properties emitted by products.js."""
    event = _event(
        event_type="inventory_list_viewed",
        properties={
            "warehouse": None,
            "client_id": None,
            "product_id": None,
            "product_category": None,
            "quantity": None,
            "filter_count": 0,
            "result_count_bucket": "11_50",
        },
    )

    response = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})

    assert response.status_code == 200
    assert response.json() == {"received": 1, "stored": 1, "rejected": 0}


def test_receive_telemetry_batch_accepts_empty_list(telemetry_client):
    response = telemetry_client.post("/telemetry/events", json={"events": []})

    assert response.status_code == 200
    assert response.json() == {"received": 0, "stored": 0, "rejected": 0}


def test_receive_all_invalid_telemetry_events(telemetry_client):
    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [
            _event(event_type="Invalid Event"),
            {"eventId": "not-a-uuid"},
        ]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 0, "rejected": 2}


def test_receive_mixed_telemetry_batch_rejects_only_invalid_items(
    telemetry_client,
):
    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [
            _event(),
            _event(
                eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12",
                properties={"reason": "unapproved"},
            ),
            None,
        ]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 3, "stored": 1, "rejected": 2}


def test_invalid_telemetry_property_value_is_rejected_individually(
    telemetry_client,
):
    invalid_event = _event(
        eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12",
        event_type="web_vital_measured",
        properties={
            "metric": "FCP",
            "value": 123.4,
            "route_family": "inventory_products",
            "page": "unapproved_page",
        },
    )

    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [_event(), invalid_event]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 1, "rejected": 1}


def test_valid_telemetry_batch_uses_one_bulk_insert(telemetry_client):
    from services.api import database

    insert_statements = []

    def record_telemetry_insert(
        connection, cursor, statement, parameters, context, executemany,
    ):
        if statement.lstrip().upper().startswith(
            "INSERT INTO TELEMETRY_EVENTS"
        ):
            insert_statements.append(statement)

    sqlalchemy_event.listen(
        database.engine, "before_cursor_execute", record_telemetry_insert)
    try:
        response = telemetry_client.post(
            "/telemetry/events",
            json={"events": [
                _event(),
                _event(eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
            ]},
        )
    finally:
        sqlalchemy_event.remove(
            database.engine, "before_cursor_execute", record_telemetry_insert)

    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 2, "rejected": 0}
    assert len(insert_statements) == 1
    assert insert_statements[0].count("), (") == 1


def test_telemetry_event_rejects_additional_envelope_fields(telemetry_client):
    event = _event(unapproved="must not be captured")
    response = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})

    assert response.status_code == 200
    assert response.json() == {"received": 1, "stored": 0, "rejected": 1}


def test_inventory_publisher_rejects_unapproved_fields_and_warehouse():
    from services.api.routes.telemetry import publish_event

    properties = {
        "warehouse": "los_angeles", "client_id": "123e4567-e89b-42d3-a456-426614174001",
        "product_id": "7", "product_category": "fashion", "quantity": 3,
        "order_id": "8",
    }
    import pytest

    for invalid in (
        {**properties, "tracking_number": "secret"},
        {**properties, "warehouse": "LA"},
    ):
        with pytest.raises(ValueError):
            publish_event("inbound_order_created", invalid, "opaque-user-id")


def test_intake_persists_events_and_deduplicates_event_ids(telemetry_client):
    from services.api import database

    event = _event(event_type="inbound_order_created", properties={
        "warehouse": "los_angeles", "client_id": "123e4567-e89b-42d3-a456-426614174001",
        "product_id": "7", "product_category": "fashion", "quantity": 4,
        "order_id": "o-1",
    })
    first = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})
    again = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})
    with database.engine.connect() as connection:
        rows = connection.execute(
            text("SELECT event_id FROM telemetry_events")).all()
    assert first.json() == {"received": 1, "stored": 1, "rejected": 0}
    assert again.json() == {"received": 1, "stored": 0, "rejected": 0}
    assert len(rows) == 1


def test_outbox_retries_with_backoff_then_dead_letters(telemetry_client, monkeypatch):
    from services.api import database
    from services.api.routes import telemetry
    from services.api.telemetry_models import TelemetryOutbox

    telemetry._store_event(telemetry.TelemetryEvent(**_event()))
    monkeypatch.setenv("TRACKFLOW_TELEMETRY_FORWARD_URL",
                       "http://sink.invalid")
    monkeypatch.setattr(telemetry.httpx, "post", lambda *a, **kw:
                        (_ for _ in ()).throw(telemetry.httpx.ConnectError("offline")))
    with Session(database.engine) as session:
        row = session.get(
            TelemetryOutbox, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
        row.next_attempt_at = telemetry.datetime.now(telemetry.timezone.utc)
        session.commit()
    telemetry._deliver_pending()
    with Session(database.engine) as session:
        row = session.get(
            TelemetryOutbox, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
        assert row.attempts == 1 and row.delivery_status == "pending"
        assert row.next_attempt_at is not None
        row.attempts = telemetry.MAX_DELIVERY_ATTEMPTS - 1
        row.next_attempt_at = telemetry.datetime.now(telemetry.timezone.utc)
        session.commit()
    telemetry._deliver_pending()
    with Session(database.engine) as session:
        row = session.get(
            TelemetryOutbox, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
        assert row.attempts == telemetry.MAX_DELIVERY_ATTEMPTS
        assert row.delivery_status == "dead_letter"
        assert row.next_attempt_at is None


def test_backend_publisher_forwards_pending_event(telemetry_client, monkeypatch):
    from services.api.routes import telemetry

    calls = []
    monkeypatch.delenv("TRACKFLOW_TELEMETRY_FORWARD_URL", raising=False)
    monkeypatch.setenv("TELEMETRY_ENDPOINT", "https://sink.example/events")
    monkeypatch.setattr(telemetry.httpx, "post", lambda url, **kwargs:
                        calls.append((url, kwargs)) or type("Response", (), {
                            "raise_for_status": lambda self: None,
                        })())
    telemetry._store_event(telemetry.TelemetryEvent(**_event()))
    telemetry._deliver_pending()

    assert calls[0][0] == "https://sink.example/events"


def test_dead_letter_admin_inspection_and_retry(telemetry_client, monkeypatch):
    from services.api import database
    from services.api.routes import telemetry
    from services.api.telemetry_models import TelemetryOutbox
    from services.api.tests.test_auth import register, token_for

    telemetry._store_event(telemetry.TelemetryEvent(**_event()))
    with Session(database.engine) as session:
        row = session.get(
            TelemetryOutbox, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
        row.delivery_status = "dead_letter"
        row.attempts = telemetry.MAX_DELIVERY_ATTEMPTS
        row.last_error = "ConnectError"
        session.commit()
    anonymous = telemetry_client.get("/admin/telemetry/dead-letters")
    assert anonymous.status_code == 401

    # Register in the isolated auth store, then grant the admin role.
    user = register(telemetry_client, email="telemetry-admin@example.com")
    from services.api.auth_service import update_user
    update_user(user["id"], {"role": "admin"})
    headers = {
        "Authorization": f"Bearer {token_for(telemetry_client, email='telemetry-admin@example.com')}"}
    listed = telemetry_client.get(
        "/admin/telemetry/dead-letters", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[
        0]["event_id"] == "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"

    monkeypatch.setenv("TRACKFLOW_TELEMETRY_FORWARD_URL",
                       "http://sink.invalid")
    monkeypatch.setattr(telemetry.httpx, "post", lambda *a, **kw:
                        (_ for _ in ()).throw(telemetry.httpx.ConnectError("offline")))
    retried = telemetry_client.post(
        "/admin/telemetry/dead-letters/retry",
        headers=headers,
        json={"event_ids": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"]},
    )
    assert retried.status_code == 200
    assert retried.json() == {"requeued": 1}
    with Session(database.engine) as session:
        row = session.get(
            TelemetryOutbox, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
        assert row.delivery_status == "pending"
        assert row.attempts == 1
