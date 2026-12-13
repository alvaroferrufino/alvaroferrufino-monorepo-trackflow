"""Tests for validated and durable telemetry intake."""

import importlib
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select


@pytest.fixture
def telemetry_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import services.api.database as database
    import services.api.main as main
    from services.api.telemetry_models import TelemetryOutbox

    test_engine = create_engine(f"sqlite:///{tmp_path / 'telemetry.db'}")
    SQLModel.metadata.create_all(test_engine)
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


def test_receive_telemetry_batch_returns_received_count(telemetry_client):
    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [
            _event(),
            _event(eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
        ]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 2}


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
    assert response.json() == {"received": 1}


def test_receive_telemetry_batch_accepts_empty_list(telemetry_client):
    response = telemetry_client.post("/telemetry/events", json={"events": []})

    assert response.status_code == 200
    assert response.json() == {"received": 0}


def test_receive_telemetry_batch_rejects_invalid_event(telemetry_client):
    response = telemetry_client.post(
        "/telemetry/events",
        json={"events": [_event(event_type="Invalid Event")]},
    )

    assert response.status_code == 422


def test_telemetry_event_rejects_additional_envelope_fields(telemetry_client):
    event = _event(unapproved="must not be captured")
    response = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})

    assert response.status_code == 422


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
    from services.api.telemetry_models import TelemetryOutbox

    event = _event(event_type="inbound_order_created", properties={
        "warehouse": "los_angeles", "client_id": "123e4567-e89b-42d3-a456-426614174001",
        "product_id": "7", "product_category": "fashion", "quantity": 4,
        "order_id": "o-1",
    })
    first = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})
    again = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})
    with Session(database.engine) as session:
        rows = session.exec(select(TelemetryOutbox)).all()
    assert first.json() == {"received": 1}
    assert again.json() == {"received": 0}
    assert len(rows) == 1 and rows[0].delivery_status == "pending"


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


def test_telemetry_endpoint_environment_forwards_pending_event(telemetry_client, monkeypatch):
    from services.api.routes import telemetry

    calls = []
    monkeypatch.delenv("TRACKFLOW_TELEMETRY_FORWARD_URL", raising=False)
    monkeypatch.setenv("TELEMETRY_ENDPOINT", "https://sink.example/events")
    monkeypatch.setattr(telemetry.httpx, "post", lambda url, **kwargs:
                        calls.append((url, kwargs)) or type("Response", (), {
                            "raise_for_status": lambda self: None,
                        })())
    event = _event()
    response = telemetry_client.post(
        "/telemetry/events", json={"events": [event]})

    assert response.status_code == 200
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
