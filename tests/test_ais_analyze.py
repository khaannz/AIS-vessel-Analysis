"""End-to-end tests for the standalone synthetic CSV workflow."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ais_analyze import analyze_csv

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "synthetic_ais.csv"
EXPECTED = ROOT / "examples" / "synthetic_journey_expected.json"
FORMAT = "%Y-%m-%d %H:%M:%S"
MMSI = "000000001"


class AnalyzeCSVTests(unittest.TestCase):
    def invoke(self, path=FIXTURE, mmsi=MMSI, timestamp_format=FORMAT):
        return subprocess.run(
            [sys.executable, str(ROOT / "ais_analyze.py"), str(path),
             "--mmsi", mmsi, "--timestamp-format", timestamp_format],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )

    def test_command_matches_expected_report(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), json.loads(EXPECTED.read_text()))
        self.assertEqual(result.stderr, "")

    def test_other_vessel_has_no_journey(self):
        report = analyze_csv(FIXTURE, "000000002", FORMAT)
        self.assertEqual(report["mmsi"], "000000002")
        self.assertEqual(report["journeys"], 0)
        self.assertIsNone(report["segments"][0]["journey_id"])
        self.assertEqual(report["state_counts"], {"stop": 1, "moving": 0, "gap": 0})

    def test_input_order_is_sorted_without_mutating_fixture(self):
        with FIXTURE.open(newline="") as stream:
            header, *rows = list(csv.reader(stream))
        with tempfile.TemporaryDirectory() as directory:
            reordered = Path(directory) / "reordered.csv"
            with reordered.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(reversed(rows))
            before = reordered.read_bytes()
            report = analyze_csv(reordered, MMSI, FORMAT)
            self.assertEqual(report, json.loads(EXPECTED.read_text()))
            self.assertEqual(before, reordered.read_bytes())

    def test_equal_timestamps_keep_source_order(self):
        with FIXTURE.open(newline="") as stream:
            header, *rows = list(csv.reader(stream))
        rows[1][header.index("# Timestamp")] = rows[0][header.index("# Timestamp")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicates.csv"
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows[:4])
            report = analyze_csv(path, MMSI, FORMAT)
            self.assertEqual(report["segments"][0]["state"], "stop")
            self.assertEqual(report["segments"][0]["observations"], 1)
            self.assertEqual(report["segments"][1]["state"], "moving")
            self.assertEqual(report["segments"][1]["duration_min"], 35.0)

    def test_unknown_vessel_fails_without_partial_report(self):
        result = self.invoke(mmsi="000000003")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No observations", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_wrong_timestamp_format_fails_preflight(self):
        result = self.invoke(timestamp_format="%d/%m/%Y")
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid_timestamp", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_bad_mmsi_fails(self):
        for mmsi in ("1", "12345678X", "١٢٣٤٥٦٧٨٩"):
            with self.subTest(mmsi=mmsi):
                with self.assertRaisesRegex(ValueError, "nine-digit"):
                    analyze_csv(FIXTURE, mmsi, FORMAT)

    def test_invalid_position_in_other_vessel_fails_strict_preflight(self):
        with FIXTURE.open(newline="") as stream:
            header, *rows = list(csv.reader(stream))
        rows[-1][header.index("Latitude")] = "91"
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.csv"
            with invalid.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows)
            result = self.invoke(path=invalid)
            self.assertEqual(result.returncode, 1)
            self.assertIn("invalid_position", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.invoke(path=Path(directory) / "missing.csv")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
