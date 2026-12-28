"""Regression cases for the reproducible reporting-loss stress example."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from examples.reporting_gap_sensitivity import build_report


ROOT = Path(__file__).resolve().parents[1]


class ReportingGapSensitivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build_report()
        cls.scenarios = {
            (row["profile"], row["sampling"]): row for row in cls.report["scenarios"]
        }

    def test_command_matches_expected_report(self):
        result = subprocess.run(
            [sys.executable, "-m", "examples.reporting_gap_sensitivity"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        expected = ROOT / "examples" / "reporting_gap_expected.json"
        self.assertEqual(json.loads(result.stdout), json.loads(expected.read_text()))

    def test_constant_motion_can_be_split_or_lost(self):
        for interval in (5, 15, 30):
            with self.subTest(interval=interval):
                row = self.scenarios["constant_motion", f"every_{interval}_min"]
                self.assertEqual(row["journey_spans_min"], [[0, 120]])
                self.assertEqual(row["state_counts"]["gap"], 0)
        sparse = self.scenarios["constant_motion", "every_40_min"]
        self.assertEqual(sparse["journeys"], 0)
        self.assertEqual(sparse["state_counts"]["gap"], 3)
        outage = self.scenarios["constant_motion", "local_outage"]
        self.assertEqual(outage["journey_spans_min"], [[0, 30], [75, 120]])
        self.assertEqual(outage["journey_elapsed_min"], 75)
        self.assertEqual(outage["state_counts"]["gap"], 1)

    def test_thinning_can_lose_journey_without_crossing_gap_threshold(self):
        dense = self.scenarios["stop_move_stop", "every_5_min"]
        self.assertEqual(dense["journey_spans_min"], [[30, 100]])
        for interval in (15, 30):
            with self.subTest(interval=interval):
                sparse = self.scenarios["stop_move_stop", f"every_{interval}_min"]
                self.assertEqual(sparse["state_counts"]["gap"], 0)
                self.assertGreater(sparse["state_counts"]["moving"], 0)
                self.assertEqual(sparse["journeys"], 0)

    def test_state_counts_and_spans_are_consistent(self):
        self.assertEqual(len(self.report["scenarios"]), 10)
        self.assertEqual(len(self.scenarios), 10)
        for row in self.report["scenarios"]:
            with self.subTest(profile=row["profile"], sampling=row["sampling"]):
                self.assertEqual(sum(row["state_counts"].values()), row["observations"])
                self.assertEqual(len(row["journey_spans_min"]), row["journeys"])
                self.assertEqual(
                    sum(end - start for start, end in row["journey_spans_min"]),
                    row["journey_elapsed_min"],
                )


if __name__ == "__main__":
    unittest.main()
