import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from packages.incident_analyzer.metrics import calculate_metrics
from packages.incident_analyzer.parser import parse_incidents

ROOT = Path(__file__).resolve().parents[3]


class MetricsTests(unittest.TestCase):
    def test_briefing_expected_metrics(self):
        metrics = calculate_metrics(parse_incidents(
            ROOT / "scripts/incidents-trackflow.csv"))
        self.assertEqual((metrics.valid_total, metrics.invalid_total), (95, 5))
        self.assertEqual(list(metrics.categories.values()),
                         [14, 38, 19, 17, 7])
        self.assertEqual(list(metrics.statuses.values()), [29, 52, 14])
        self.assertEqual(metrics.countries, {"US": 50, "ES": 45})
        self.assertEqual(metrics.closed_satisfaction_average.quantize(
            Decimal("0.01")), Decimal("3.06"))
        self.assertEqual(list(metrics.satisfaction_scores.values()), [
                         6, 11, 15, 14, 6])

    def test_cli_prints_report_without_emails(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/analyze.py"),
                 str(ROOT / "scripts/incidents-trackflow.csv")],
                input="n\n", text=True, capture_output=True, cwd=directory, check=True,
            )
        self.assertIn("Valid records ................ 95", result.stdout)
        self.assertIn("Average score: 3.06 / 5.00", result.stdout)
        self.assertNotIn("@", result.stdout)
        self.assertNotIn("@", result.stderr)


if __name__ == "__main__":
    unittest.main()
