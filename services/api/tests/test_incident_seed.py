import sys
import tempfile
import unittest
from pathlib import Path
from importlib import import_module

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

Incident = import_module("services.api.incident_models").Incident
seed = import_module("scripts.seed_incidents").seed
TinyDB = import_module("tinydb").TinyDB
ValidationError = import_module("pydantic").ValidationError


class IncidentModelTests(unittest.TestCase):
    def test_defaults_and_required_validated_fields(self):
        incident = Incident(title="Example", description="Details", category="other",
                            origin="internal", branch="central")
        self.assertTrue(incident.id)
        self.assertEqual(incident.status, "open")
        self.assertIsNotNone(incident.created_at.tzinfo)
        self.assertIsNotNone(incident.updated_at.tzinfo)

    def test_invalid_values_and_missing_branch_are_rejected(self):
        values = {"title": "Example", "description": "Details", "category": "other",
                  "origin": "internal", "branch": "central"}
        for invalid in ({**values, "branch": ""}, {**values, "category": "unknown"},
                        {key: value for key, value in values.items() if key != "branch"}):
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                Incident(**invalid)


class IncidentSeedTests(unittest.TestCase):
    def test_seed_and_repeated_run(self):
        csv_path = ROOT / "scripts/incidents-trackflow.csv"
        with tempfile.TemporaryDirectory() as directory:
            with TinyDB(Path(directory) / "incidents.json") as db:
                records, keys = db.table("incidents"), db.table(
                    "incident_import_keys")
                first = seed(csv_path, records=records, import_keys=keys)
                self.assertEqual(first["inserted"], 95)
                self.assertEqual(first["invalid_rows"], 5)
                self.assertEqual(len(records), 95)
                self.assertNotIn("incident_id", records.all()[0])
                second = seed(csv_path, records=records, import_keys=keys)
                self.assertEqual(second["inserted"], 0)
                self.assertEqual(second["duplicate_rows"], 95)
                self.assertEqual(len(records), 95)

    def test_seed_keeps_other_tables_isolated(self):
        with tempfile.TemporaryDirectory() as directory:
            with TinyDB(Path(directory) / "isolated.json") as db:
                suppliers = db.table("suppliers")
                suppliers.insert({"name": "preserve me"})
                seed(ROOT / "scripts/incidents-trackflow.csv",
                     records=db.table("incidents"), import_keys=db.table("incident_import_keys"))
                self.assertEqual(suppliers.all(), [{"name": "preserve me"}])


if __name__ == "__main__":
    unittest.main()
