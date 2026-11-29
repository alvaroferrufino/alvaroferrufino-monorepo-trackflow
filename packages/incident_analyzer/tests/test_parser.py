import csv
import tempfile
import unittest
from pathlib import Path

from packages.incident_analyzer.parser import parse_incidents
from packages.incident_analyzer.schema import COLUMNS

ROOT = Path(__file__).resolve().parents[3]


class ParserTests(unittest.TestCase):
    def test_briefing_dataset_exact_header_and_private_email(self):
        path = ROOT / "scripts/incidents-trackflow.csv"
        with path.open(encoding="utf-8", newline="") as f:
            self.assertEqual(next(csv.reader(f)), list(COLUMNS))
        parsed = parse_incidents(path)
        self.assertEqual((len(parsed.incidents), parsed.invalid_rows), (95, 5))
        self.assertFalse(any(hasattr(incident, "customer_email")
                         for incident in parsed.incidents))
        self.assertEqual(parsed.errors["invalid_tracking_number"], 1)
        self.assertEqual(parsed.errors["carrier_country_mismatch"], 1)
        self.assertEqual(parsed.errors["invalid_category"], 1)
        self.assertEqual(parsed.errors["invalid_email"], 1)
        self.assertEqual(parsed.errors["closed_without_score"], 1)

    def test_wrong_header_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong.csv"
            path.write_text("incident_id,date\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_incidents(path)

    def test_required_rules_and_integer_scores(self):
        valid = ["TRF-100001", "2024-02-01", "US", "B2C", "TRACKING1",
                 "UPS", "DAMAGE", "A damaged item reported", "CLOSED", "masked@invalid", "5"]
        rows = [valid.copy() for _ in range(4)]
        rows[0][4] = "SHORT"
        rows[1][5] = "MRW"
        rows[2][6] = "UNKNOWN"
        rows[3][10] = "2.5"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(COLUMNS)
                writer.writerows(rows)
            parsed = parse_incidents(path)
        self.assertEqual((len(parsed.incidents), parsed.invalid_rows), (0, 4))
        self.assertEqual(parsed.errors["invalid_tracking_number"], 1)
        self.assertEqual(parsed.errors["carrier_country_mismatch"], 1)
        self.assertEqual(parsed.errors["invalid_category"], 1)
        self.assertEqual(parsed.errors["invalid_satisfaction_score"], 1)


if __name__ == "__main__":
    unittest.main()
