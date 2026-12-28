"""Check the extracted segmenter against the actual notebook cell.

Only the journey-segmentation cell is executed, on fictional prepared tracks.
No notebook kernel, real AIS data, plotting or geospatial dependencies are needed.
"""
import contextlib
import io
import json
import random
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from ais_journey import segment_vessel

ROOT = Path(__file__).resolve().parents[1]
TIMESTAMP = "# Timestamp"


class NotebookParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        notebook = json.loads(
            (ROOT / "Notebook" / "ais_data_analysis.ipynb").read_text(encoding="utf-8")
        )
        sources = [
            "".join(cell["source"])
            for cell in notebook["cells"]
            if cell["cell_type"] == "code"
        ]
        candidates = [
            source for source in sources
            if source.lstrip().startswith("# Simple thresholds")
        ]
        if len(candidates) != 1:
            raise AssertionError("Locate and review the notebook segmentation cell")
        cls.reference = compile(candidates[0], "notebook:journey-segmentation", "exec")

    def assert_parity(self, track):
        prepared = track.copy(deep=True)
        prepared["dt_min"] = prepared[TIMESTAMP].diff().dt.total_seconds() / 60
        namespace = {"vessel": prepared, "pd": pd, "np": np}
        with contextlib.redirect_stdout(io.StringIO()):
            exec(self.reference, namespace)
        actual_rows, actual_stats = segment_vessel(track)
        assert_frame_equal(actual_rows, namespace["vessel"], check_exact=True)
        assert_frame_equal(actual_stats, namespace["segment_stats"], check_exact=True)

    def test_synthetic_fixture_vessels(self):
        fixture = pd.read_csv(ROOT / "examples" / "synthetic_ais.csv", dtype={"MMSI": str})
        fixture[TIMESTAMP] = pd.to_datetime(
            fixture[TIMESTAMP], format="%Y-%m-%d %H:%M:%S"
        )
        for mmsi, track in fixture.groupby("MMSI"):
            with self.subTest(mmsi=mmsi):
                self.assert_parity(track.sort_values(TIMESTAMP, kind="stable"))

    def test_seeded_tracks_with_thresholds_and_reporting_gaps(self):
        rng = random.Random(20261228)
        start = pd.Timestamp("2026-01-01")
        for case in range(32):
            count = rng.randint(1, 60)
            minutes = np.cumsum(
                [0] + [rng.choice([0, 1, 9, 10, 29, 30, 31, 60]) for _ in range(count - 1)]
            )
            speeds = [rng.choice([0, 0.99, 1, 1.01, 2.99, 3, 3.01, 5, 12])
                      for _ in range(count)]
            track = pd.DataFrame({
                TIMESTAMP: start + pd.to_timedelta(minutes, unit="min"),
                "SOG": speeds,
                "MMSI": "000000001",
            })
            with self.subTest(case=case, observations=count):
                self.assert_parity(track)


if __name__ == "__main__":
    unittest.main()
