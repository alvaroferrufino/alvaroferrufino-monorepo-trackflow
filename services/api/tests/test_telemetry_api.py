"""Tests for the telemetry intake stub."""

from fastapi.testclient import TestClient

from services.api.main import app

client = TestClient(app)


def _event(**overrides):
    event = {
        "eventId": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
        "timestamp": "2026-12-13T12:30:00Z",
        "sessionId": None,
        "userId": None,
        "event_type": "inbound_order_created",
        "schemaVersion": "1.0",
        "requestId": None,
        "properties": {"warehouse": "los_angeles"},
    }
    event.update(overrides)
    return event


def test_receive_telemetry_batch_returns_received_count():
    response = client.post(
        "/telemetry/events",
        json={"events": [
            _event(),
            _event(eventId="a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
        ]},
    )

    assert response.status_code == 200
    assert response.json() == {"received": 2}


def test_receive_telemetry_batch_accepts_empty_list():
    response = client.post("/telemetry/events", json={"events": []})

    assert response.status_code == 200
    assert response.json() == {"received": 0}


def test_receive_telemetry_batch_rejects_invalid_event():
    response = client.post(
        "/telemetry/events",
        json={"events": [_event(event_type="Invalid Event")]},
    )

    assert response.status_code == 422


def test_telemetry_event_rejects_additional_envelope_fields():
    event = _event(unapproved="must not be captured")
    response = client.post("/telemetry/events", json={"events": [event]})

    assert response.status_code == 422
