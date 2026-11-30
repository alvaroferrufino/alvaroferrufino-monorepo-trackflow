import unittest
from pathlib import Path

from packages.shared.incidents import (
    BRANCH_LABELS,
    CATEGORIES,
    IncidentValidationError,
    import_historical_csv,
    is_valid_status_transition,
    validate_incident,
    validate_status_transition,
)

ROOT = Path(__file__).resolve().parents[3]


class IncidentContractTests(unittest.TestCase):
    def test_branch_labels_and_vocabulary(self):
        self.assertEqual(BRANCH_LABELS["central"], "Central")
        self.assertEqual(
            BRANCH_LABELS["la_warehouse"], "Los Ángeles — Almacén")
        self.assertEqual(BRANCH_LABELS["la_office"], "Los Ángeles — Oficina")
        self.assertEqual(
            BRANCH_LABELS["zaragoza_warehouse"], "Zaragoza — Almacén")
        self.assertEqual(
            BRANCH_LABELS["zaragoza_office"], "Zaragoza — Oficina")
        self.assertEqual(len(CATEGORIES), 9)

    def test_required_fields_enums_and_central_branch(self):
        good = {
            "title": "A title", "description": "Details", "branch": "central",
            "category": "other", "status": "open", "origin": "internal",
        }
        self.assertEqual(validate_incident(good)["branch"], "central")
        for changed in ({**good, "branch": ""}, {**good, "category": "unknown"},
                        {key: value for key, value in good.items() if key != "branch"}):
            with self.subTest(changed=changed), self.assertRaises(IncidentValidationError):
                validate_incident(changed)

    def test_lifecycle_transitions(self):
        self.assertTrue(is_valid_status_transition("open", "in_progress"))
        self.assertTrue(is_valid_status_transition("open", "discarded"))
        self.assertTrue(is_valid_status_transition("in_progress", "resolved"))
        self.assertTrue(is_valid_status_transition("in_progress", "discarded"))
        self.assertFalse(is_valid_status_transition("open", "resolved"))
        self.assertFalse(is_valid_status_transition("resolved", "open"))
        self.assertFalse(is_valid_status_transition("discarded", "open"))
        validate_status_transition("in_progress", "resolved")
        with self.assertRaises(IncidentValidationError):
            validate_status_transition("resolved", "discarded")


class HistoricalImportTests(unittest.TestCase):
    def test_briefing_csv_validates_maps_and_counts(self):
        result = import_historical_csv(
            ROOT / "scripts/incidents-trackflow.csv")
        self.assertEqual((len(result.incidents), result.invalid_rows), (95, 5))
        self.assertEqual(result.duplicate_rows, 0)
        self.assertEqual(result.incidents[0]["origin"], "customer")
        self.assertEqual(result.incidents[0]["branch"], "zaragoza_office")
        self.assertEqual(result.incidents[0]["category"], "returns_issue")
        self.assertEqual(result.incidents[0]["status"], "open")
        self.assertEqual(
            result.incidents[0]["created_at"], "2024-01-08T00:00:00Z")
        self.assertEqual(
            result.incidents[0]["updated_at"], result.incidents[0]["created_at"])
        self.assertNotIn("incident_id", result.incidents[0])

    def test_duplicate_ids_are_skipped(self):
        path = ROOT / "scripts/incidents-trackflow.csv"
        result = import_historical_csv(
            path, existing_incident_ids={"TRF-000001"})
        self.assertEqual(len(result.incidents), 94)
        self.assertEqual(result.duplicate_rows, 1)

    def test_title_is_truncated_to_120_characters(self):
        result = import_historical_csv(
            ROOT / "scripts/incidents-trackflow.csv")
        self.assertTrue(
            all(0 < len(row["title"]) <= 120 for row in result.incidents))


if __name__ == "__main__":
    unittest.main()
