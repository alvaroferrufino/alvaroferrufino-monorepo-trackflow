import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from services.api.main import app


class IncidentManagerApiTests(unittest.TestCase):
    def setUp(self):
        from services.api.auth_service import create_user, get_user_by_email
        from services.api.auth_models import UserRole
        os.environ.setdefault("TRACKFLOW_SECRET_KEY",
                              "test-only-secret-key-long-enough")
        os.environ.setdefault("TRACKFLOW_AUTH_DB",
                              "/tmp/trackflow-manager-api-auth.json")
        try:
            user = create_user("manager-api-test@example.com",
                               "secret-pass-123", UserRole.USER)
        except Exception:
            user = get_user_by_email("manager-api-test@example.com")
        from services.api.auth import create_access_token
        user_id = user.doc_id if hasattr(user, "doc_id") else user["id"]
        self.headers = {
            "Authorization": f"Bearer {create_access_token(user_id)}"}
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch("services.api.incidents_database.DB_PATH",
                              Path(self.temp.name) / "incidents.json")
        self.db_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.db_patch.stop()
        self.temp.cleanup()

    @staticmethod
    def payload(**changes):
        value = {"title": "Package delayed", "description": "Carrier delay reported",
                 "category": "carrier_issue", "origin": "branch", "branch": "central"}
        value.update(changes)
        return value

    def test_crud_filters_transitions_and_summary(self):
        empty = self.client.get("/api/incidents/summary", headers=self.headers)
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["total"], 0)
        self.assertTrue(all(value == 0 for group in
                            (empty.json()["status"], empty.json()["category"],
                             empty.json()["origin"], empty.json()["branch"])
                            for value in group.values()))

        created = self.client.post(
            "/api/incidents", json=self.payload(), headers=self.headers)
        self.assertEqual(created.status_code, 201)
        incident = created.json()
        self.assertEqual(incident["status"], "open")
        self.assertTrue(incident["id"])
        self.assertEqual(self.client.get("/api/incidents",
                         headers=self.headers).json(), [incident])
        self.assertEqual(self.client.get("/api/incidents", params={"status": "open", "branch": "central"},
                                         headers=self.headers).json(), [incident])
        self.assertEqual(self.client.get("/api/incidents", params={"origin": "customer"},
                                         headers=self.headers).json(), [])
        self.assertEqual(self.client.get(f"/api/incidents/{incident['id']}",
                                         headers=self.headers).json(), incident)

        updated = self.client.patch(f"/api/incidents/{incident['id']}/status",
                                    json={"status": "in_progress"}, headers=self.headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["status"], "in_progress")
        updated = self.client.patch(f"/api/incidents/{incident['id']}/status",
                                    json={"status": "resolved"}, headers=self.headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["status"], "resolved")
        self.assertEqual(self.client.patch(f"/api/incidents/{incident['id']}/status",
                                           json={"status": "open"}, headers=self.headers).status_code, 400)
        summary = self.client.get(
            "/api/incidents/summary", headers=self.headers).json()
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["status"]["resolved"], 1)
        self.assertEqual(summary["category"]["carrier_issue"], 1)
        self.assertEqual(summary["origin"]["branch"], 1)
        self.assertEqual(summary["branch"]["central"], 1)

    def test_validation_missing_ids_and_auth(self):
        for field, invalid in (("title", ""), ("branch", "invalid"),
                               ("category", "invalid"), ("origin", "invalid")):
            response = self.client.post("/api/incidents", json=self.payload(**{field: invalid}),
                                        headers=self.headers)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["detail"]["field"], field)
        missing = self.client.post(
            "/api/incidents", json={"title": "Only"}, headers=self.headers)
        self.assertEqual(missing.status_code, 400)
        self.assertIn("field", missing.json()["detail"])
        self.assertEqual(self.client.get(
            "/api/incidents/missing", headers=self.headers).status_code, 404)
        self.assertEqual(self.client.patch("/api/incidents/missing/status",
                                           json={"status": "resolved"}, headers=self.headers).status_code, 404)
        with patch.dict(os.environ, {"TRACKFLOW_AUTH_REQUIRED": "true"}):
            self.assertEqual(self.client.get(
                "/api/incidents").status_code, 401)

    def test_local_development_mode_allows_incident_manager_without_token(self):
        with patch.dict(os.environ, {"TRACKFLOW_AUTH_REQUIRED": "false"}):
            self.assertEqual(self.client.get(
                "/api/incidents").status_code, 200)
            created = self.client.post(
                "/api/incidents", json=self.payload())
        self.assertEqual(created.status_code, 201)

    def test_new_incidents_must_start_open(self):
        for status in ("in_progress", "resolved", "discarded"):
            response = self.client.post(
                "/api/incidents", json=self.payload(status=status), headers=self.headers)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["detail"]["field"], "status")
        created = self.client.post(
            "/api/incidents", json=self.payload(status="open"), headers=self.headers)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["status"], "open")

    def test_invalid_transition_and_not_found(self):
        incident = self.client.post(
            "/api/incidents", json=self.payload(), headers=self.headers).json()
        response = self.client.patch(f"/api/incidents/{incident['id']}/status",
                                     json={"status": "resolved"}, headers=self.headers)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["field"], "status")

    def test_rejects_unsupported_fields_and_missing_status(self):
        unsupported = self.client.post(
            "/api/incidents", json=self.payload(priority="urgent"), headers=self.headers)
        assert unsupported.status_code == 400
        assert unsupported.json()["detail"]["field"] == "priority"

        incident = self.client.post(
            "/api/incidents", json=self.payload(), headers=self.headers).json()
        missing_status = self.client.patch(
            f"/api/incidents/{incident['id']}/status", json={}, headers=self.headers)
        assert missing_status.status_code == 400
        assert missing_status.json()["detail"]["field"] == "status"

    def test_incident_summary_counts_multiple_operational_groups(self):
        self.client.post("/api/incidents", json=self.payload(),
                         headers=self.headers)
        second = self.client.post("/api/incidents", json=self.payload(
            title="Late pickup", category="delivery_failure", origin="customer", branch="central"
        ), headers=self.headers)
        self.assertEqual(second.status_code, 201, second.text)

        summary = self.client.get(
            "/api/incidents/summary", headers=self.headers).json()
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["status"]["open"], 2)
        self.assertEqual(summary["category"]["delivery_failure"], 1)
        self.assertEqual(summary["origin"]["customer"], 1)


if __name__ == "__main__":
    unittest.main()
