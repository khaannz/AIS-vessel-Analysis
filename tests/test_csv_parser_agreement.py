"""Regression tests for real disagreements between preflight and CSV ingestion."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ais_csv_check import REQUIRED_COLUMNS, inspect_csv, read_vessel_csv
from ais_analyze import analyze_csv

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "%Y-%m-%d %H:%M:%S"
MMSI = "000000001"
OTHER = "000000002"
VALID = [
    "2026-01-01 10:00:00", MMSI, "54", "8", "4", "90", "90",
    "Moored", "SYNTHETIC", "Cargo",
]


class CSVParserAgreementTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "data.csv"

    def write_rows(self, columns, rows):
        with self.path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            writer.writerows(rows)

    def invoke(self, script, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / script), str(self.path),
             "--timestamp-format", FORMAT, *args],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )

    def assert_read_error(self, message):
        for script, args in (
            ("ais_csv_check.py", ()),
            ("ais_analyze.py", ("--mmsi", OTHER)),
        ):
            with self.subTest(script=script):
                result = self.invoke(script, *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_nul_header_cannot_redirect_vessel_selection(self):
        # Pandas' former C-parser pass truncated the first header at the NUL,
        # treated it as MMSI, and selected this observation for the wrong vessel.
        self.write_rows(("MMSI\x00extra", *REQUIRED_COLUMNS), [[OTHER, *VALID]])
        self.assert_read_error("NUL byte in CSV header")

    def test_nul_in_extra_field_is_rejected(self):
        self.write_rows((*REQUIRED_COLUMNS, "extra"), [[*VALID, "a\x00b"]])
        self.assert_read_error("NUL byte in CSV record")

    def test_unterminated_quoted_field_is_rejected(self):
        self.path.write_text(
            ",".join(REQUIRED_COLUMNS) + "\n" + ",".join(VALID[:-1]) + ',"Cargo\n',
            encoding="utf-8",
        )
        self.assert_read_error("unexpected end of data")

    def test_missing_extra_field_is_malformed_even_if_required_fields_present(self):
        self.write_rows((*REQUIRED_COLUMNS, "extra"), [VALID])
        report, observations = read_vessel_csv(self.path, MMSI, FORMAT)
        self.assertFalse(report["ok"])
        self.assertEqual(report["issues"], {"malformed_row": 1})
        self.assertEqual(observations, [])
        result = self.invoke("ais_analyze.py", "--mmsi", MMSI)
        self.assertEqual(result.returncode, 1)
        self.assertIn("malformed_row", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_valid_bom_quoted_multiline_fields_and_numeric_values(self):
        first = VALID.copy()
        first[1] = " " + MMSI + " "
        first[4] = " 4e0 "
        first[8] = 'SYNTHETIC, "A"\nsecond line'
        second = VALID.copy()
        second[0] = "2026-01-01 10:10:00"
        foreign = VALID.copy()
        foreign[1] = OTHER
        self.write_rows((*REQUIRED_COLUMNS, "extra"),
                        [[*first, "x"], [*second, ""], [*foreign, "z"]])
        preflight = inspect_csv(self.path, FORMAT)
        self.assertTrue(preflight["ok"])
        self.assertEqual(preflight["rows_checked"], 3)
        report, observations = read_vessel_csv(self.path, MMSI, FORMAT)
        self.assertEqual(report, preflight)
        self.assertEqual(len(observations), 2)
        self.assertEqual(observations[0][1:], (MMSI, 4.0))
        result = self.invoke("ais_analyze.py", "--mmsi", MMSI)
        self.assertEqual(result.returncode, 0, result.stderr)
        journey = json.loads(result.stdout)
        self.assertEqual(journey["observations"], 2)
        self.assertEqual(journey["journeys"], 1)
        self.assertEqual(journey["segments"][0]["duration_min"], 10.0)

    def test_nonstandard_numeric_strings_are_rejected_by_preflight(self):
        grouped = VALID.copy()
        grouped[4] = "4_0"
        nonascii = VALID.copy()
        nonascii[4] = "٤"
        self.write_rows(REQUIRED_COLUMNS, [grouped, nonascii])
        report = inspect_csv(self.path, FORMAT)
        self.assertEqual(report["issues"], {"invalid_speed": 2})
        self.assertFalse(report["ok"])

    def test_later_invalid_vessel_discards_previous_selected_rows(self):
        foreign = VALID.copy()
        foreign[1] = OTHER
        foreign[2] = "91"
        self.write_rows(REQUIRED_COLUMNS, [VALID, foreign])
        report, observations = read_vessel_csv(self.path, MMSI, FORMAT)
        self.assertFalse(report["ok"])
        self.assertEqual(observations, [])

    def test_fixed_offset_timestamp_is_preserved(self):
        first = VALID.copy()
        second = VALID.copy()
        first[0] += "+0100"
        second[0] = "2026-01-01 10:10:00+0100"
        self.write_rows(REQUIRED_COLUMNS, [first, second])
        result = analyze_csv(self.path, MMSI, FORMAT + "%z")
        self.assertEqual(result["journeys"], 1)
        self.assertEqual(result["segments"][0]["start_time"], "2026-01-01T10:00:00+01:00")

    def test_mixed_timezone_offsets_require_explicit_normalization(self):
        first = VALID.copy()
        second = VALID.copy()
        first[0] += "+0100"
        second[0] = "2026-01-01 11:10:00+0200"
        self.write_rows(REQUIRED_COLUMNS, [first, second])
        with self.assertRaises(ValueError):
            analyze_csv(self.path, MMSI, FORMAT + "%z")


if __name__ == "__main__":
    unittest.main()
