"""Tests for authenticated candidate records and notes."""

import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACKFLOW_RECORDS_DB", str(tmp_path / "records.json"))
    monkeypatch.setenv("TRACKFLOW_AUTH_DB", str(tmp_path / "auth.json"))
    monkeypatch.setenv("TRACKFLOW_SECRET_KEY",
                       "record-tests-secret-key-long-enough")
    import services.api.records_database as records_database
    import services.api.auth_database as auth_database
    import services.api.auth_service as auth_service
    import services.api.auth as auth
    import services.api.routes.records as records
    import services.api.main as main
    importlib.reload(records_database)
    importlib.reload(auth_database)
    importlib.reload(auth_service)
    importlib.reload(auth)
    importlib.reload(records)
    importlib.reload(main)
    from services.api.auth_service import create_user
    from services.api.auth_models import UserRole
    from services.api.auth import create_access_token
    user = create_user("records@example.com", "secret-pass-123", UserRole.USER)
    with TestClient(main.app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {create_access_token(user['id'])}"
        yield test_client


def record_payload(**changes):
    return {
        "full_name": "Ada Candidate", "email": "ada@example.com", "phone": "+34600000000",
        "phone_country": "ES", "position": "AI Engineer", "experience_years": 3.5,
        "linkedin_url": None, "cv_url": None,
        "cv_file": {"name": "cv.pdf", "type": "application/pdf", "size": 1, "content_base64": "YQ=="},
        "country": "ES", "location": "Madrid", "work_authorization": "valid_permit",
        "availability": 0, "availability_details": None, "expected_salary": 40000,
        "recruitment_source": "linkedin", "relevant_urls": [], "additional_files": [],
        **changes,
    }


def test_records_crud_filters_pagination_and_notes(client):
    assert client.get("/records").status_code == 200
    first = client.post("/records", json=record_payload()).json()
    assert (first["status"], first["stage"]) == ("received", "pending")
    assert client.get("/records").json()["data"][0]["status"] == "received"
    second = client.post(
        "/records", json=record_payload(email="b@example.com", status="interview")).json()
    assert first["cv_file"]["name"] == "cv.pdf"
    assert client.get(
        "/records?status=interview&page=1&limit=1").json() == {"data": [second], "total": 1}
    assert client.get(
        f"/records/{first['id']}").json()["email"] == "ada@example.com"
    updated = client.put(
        f"/records/{first['id']}", json=record_payload(position="Backend Developer"))
    assert updated.json()["position"] == "Backend Developer"
    assert client.patch(
        f"/records/{first['id']}", json={"stage": "screening"}).json()["stage"] == "screening"
    note = client.post(
        f"/records/{first['id']}/notes", json={"author": "HR", "content": "Contactar"}).json()
    assert client.get(f"/records/{first['id']}/notes").json() == [note]
    assert client.delete(
        f"/records/{first['id']}/notes/{note['id']}").status_code == 204
    assert client.get(f"/records/{first['id']}/notes").json() == []


def test_legacy_defaults_are_normalized_and_put_preserves_status_stage(client):
    first = client.post(
        "/records", json=record_payload(status="new", stage="new")).json()
    assert (first["status"], first["stage"]) == ("received", "pending")
    result = client.put(
        f"/records/{first['id']}", json=record_payload(position="Updated"))
    assert result.status_code == 200
    assert result.json()["position"] == "Updated"
    assert (result.json()["status"], result.json()
            ["stage"]) == ("received", "pending")
    assert client.patch(
        f"/records/{first['id']}", json={"stage": "review"}).json()["stage"] == "review"


def test_records_requires_auth():
    from services.api.main import app
    assert TestClient(app).get("/records").status_code == 401


def test_records_cache_hit_write_invalidation_and_user_isolation(client, caplog):
    import logging
    from services.api.routes.records import records_cache

    records_cache.clear()
    caplog.set_level(logging.INFO, logger="api.cache")
    first = client.post("/records", json=record_payload()).json()
    initial = client.get("/records").json()
    assert client.get("/records").json() == initial  # hit
    assert "CACHE MISS" in caplog.text and "CACHE HIT" in caplog.text
    note = client.post(f"/records/{first['id']}/notes", json={
        "author": "HR", "content": "Cache invalidation"
    }).json()
    assert client.get("/records").json()["data"][0]["notes"] == [note]

    from services.api.auth_service import create_user
    from services.api.auth_models import UserRole
    from services.api.auth import create_access_token
    second_user = create_user(
        "other@example.com", "another-secret-123", UserRole.USER)
    from services.api.main import app
    other = TestClient(app)
    other.headers["Authorization"] = f"Bearer {create_access_token(second_user['id'])}"
    # Distinct key per identity: the second user's first lookup is a miss.
    response = other.get("/records")
    assert response.status_code == 200
    assert response.json() == client.get("/records").json()
    assert caplog.text.count("CACHE MISS") >= 3


def test_record_validation_pagination_and_not_found(client):
    invalid = client.post("/records", json=record_payload(experience_years=51))
    assert invalid.status_code == 422
    first = client.post("/records", json=record_payload()).json()
    client.post("/records", json=record_payload(email="second@example.com"))

    page = client.get("/records?page=2&limit=1").json()
    assert page["total"] == 2
    assert len(page["data"]) == 1
    assert client.get("/records/not-a-record").status_code == 404
    assert client.patch(
        f"/records/{first['id']}", json={"position": "Ignored"}).status_code == 422


def test_note_validation_and_missing_note(client):
    record = client.post("/records", json=record_payload()).json()
    assert client.post(f"/records/{record['id']}/notes", json={
        "author": "", "content": "Contactar"
    }).status_code == 422
    assert client.delete(
        f"/records/{record['id']}/notes/missing").status_code == 404
    assert client.post("/records/missing/notes", json={
        "author": "HR", "content": "Contactar"
    }).status_code == 404
