import csv
import tempfile
import unittest
from pathlib import Path

from ais_csv_check import REQUIRED_COLUMNS, inspect_csv

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "synthetic_ais.csv"
FORMAT = "%Y-%m-%d %H:%M:%S"
VALID = ["2026-01-01 10:00:00", "000000001", "54", "8", "0.5",
         "90", "90", "Moored", "SYNTHETIC", "Cargo"]


class AISCSVCheckTests(unittest.TestCase):
    def inspect_rows(self, rows, columns=REQUIRED_COLUMNS, timestamp_format=FORMAT):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "data.csv"
            with filename.open("w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(rows)
            return inspect_csv(filename, timestamp_format)

    def test_synthetic_fixture(self):
        report = inspect_csv(FIXTURE, FORMAT)
        self.assertTrue(report["ok"])
        self.assertEqual(report["rows_checked"], 5)

    def test_missing_header(self):
        report = self.inspect_rows([], REQUIRED_COLUMNS[:-1])
        self.assertFalse(report["ok"])
        self.assertEqual(report["missing_columns"], ["Ship type"])

    def test_duplicate_header(self):
        report = self.inspect_rows([], REQUIRED_COLUMNS + ("MMSI",))
        self.assertEqual(report["duplicate_columns"], ["MMSI"])

    def test_empty_data(self):
        self.assertFalse(self.inspect_rows([])["ok"])

    def test_nonfinite_and_out_of_range_positions(self):
        bad_lat = VALID.copy()
        bad_lat[2] = "91"
        bad_lon = VALID.copy()
        bad_lon[3] = "NaN"
        report = self.inspect_rows([bad_lat, bad_lon])
        self.assertEqual(report["issues"], {"invalid_position": 2})

    def test_zero_coordinate_and_invalid_speed(self):
        row = VALID.copy()
        row[2:5] = ["0", "0", "-1"]
        report = self.inspect_rows([row])
        self.assertEqual(report["issues"], {"invalid_speed": 1, "zero_position": 1})

    def test_missing_timestamp_and_bad_mmsi(self):
        row = VALID.copy()
        row[:2] = ["", "12"]
        report = self.inspect_rows([row])
        self.assertEqual(report["issues"], {"invalid_mmsi_format": 1, "missing_timestamp": 1})

    def test_explicit_timestamp_format(self):
        row = VALID.copy()
        row[0] = "01/02/2026"
        self.assertEqual(self.inspect_rows([row])["issues"], {"invalid_timestamp": 1})
        self.assertTrue(self.inspect_rows([row], timestamp_format=None)["ok"])

    def test_wrong_column_count(self):
        report = self.inspect_rows([VALID[:-1], VALID + ["extra"]])
        self.assertEqual(report["issues"], {"malformed_row": 2})


if __name__ == "__main__":
    unittest.main()
