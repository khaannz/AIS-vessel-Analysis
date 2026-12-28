"""Regression cases for the notebook's journey-segmentation heuristic."""
import unittest
from pathlib import Path

import pandas as pd
from pandas.testing import assert_frame_equal

from ais_journey import segment_vessel

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "synthetic_ais.csv"
TIMESTAMP = "# Timestamp"


def track(minutes, speeds):
    return pd.DataFrame({
        TIMESTAMP: pd.Timestamp("2026-01-01") + pd.to_timedelta(minutes, unit="min"),
        "SOG": pd.Series(speeds, dtype="float64"),
        "MMSI": "000000001",
    })


class JourneySegmentationTests(unittest.TestCase):
    def test_synthetic_fixture_expected_states_and_journey(self):
        frame = pd.read_csv(FIXTURE, dtype={"MMSI": str})
        frame[TIMESTAMP] = pd.to_datetime(frame[TIMESTAMP], format="%Y-%m-%d %H:%M:%S")
        a = frame[frame["MMSI"] == "000000001"].copy()
        rows, summary = segment_vessel(a)
        self.assertEqual(rows["state"].tolist(), ["stop", "moving", "moving", "moving"])
        self.assertEqual(rows["segment_id"].tolist(), [1, 2, 2, 2])
        self.assertTrue(pd.isna(rows["journey_id"].iloc[0]))
        self.assertEqual(rows["journey_id"].iloc[1:].tolist(), [1, 1, 1])
        self.assertAlmostEqual(summary.loc[2, "avg_speed"], 9.1 / 3)
        self.assertEqual(summary.loc[2, "duration_min"], 30)
        b = frame[frame["MMSI"] == "000000002"].copy()
        rows_b, _ = segment_vessel(b)
        self.assertEqual(rows_b["state"].tolist(), ["stop"])
        self.assertTrue(rows_b["journey_id"].isna().all())

    def test_exact_speed_and_duration_thresholds(self):
        rows, _ = segment_vessel(track([0, 10], [3, 3]))
        self.assertEqual(rows["journey_id"].tolist(), [1, 1])
        short, _ = segment_vessel(track([0, 9.99], [3, 3]))
        self.assertTrue(short["journey_id"].isna().all())
        slow, _ = segment_vessel(track([0, 10], [2.99, 2.99]))
        self.assertTrue(slow["journey_id"].isna().all())

    def test_stop_threshold_strictly_less_than_one(self):
        stop, _ = segment_vessel(track([0, 1], [0.99, 0.99]))
        moving, _ = segment_vessel(track([0, 1], [1, 1]))
        self.assertEqual(stop["state"].tolist(), ["stop", "stop"])
        self.assertEqual(moving["state"].tolist(), ["moving", "moving"])

    def test_gap_threshold_and_separate_journeys(self):
        rows, _ = segment_vessel(track([0, 30, 61, 71, 81], [4] * 5))
        self.assertEqual(rows["state"].tolist(), ["moving", "moving", "gap", "moving", "moving"])
        self.assertEqual(rows["segment_id"].tolist(), [1, 1, 2, 3, 3])
        self.assertEqual(rows["journey_id"].iloc[:2].tolist(), [1, 1])
        self.assertTrue(pd.isna(rows["journey_id"].iloc[2]))
        self.assertEqual(rows["journey_id"].iloc[3:].tolist(), [2, 2])

    def test_gap_precedence_and_rolling_window_not_reset(self):
        rows, _ = segment_vessel(track([0, 40, 41, 42, 43, 44], [5, 0, 0, 0, 0, 0]))
        self.assertEqual(rows["state"].tolist(), ["moving", "gap", "moving", "moving", "moving", "stop"])
        self.assertEqual(rows["SOG_smooth"].tolist(), [5, 2.5, 5 / 3, 1.25, 1, 0])

    def test_duplicate_timestamps_and_input_immutability(self):
        original = track([0, 0, 10], [3, 3, 3])
        original.index = [7, 7, 29]
        snapshot = original.copy(deep=True)
        rows, summary = segment_vessel(original)
        assert_frame_equal(original, snapshot)
        self.assertEqual(rows.index.tolist(), [7, 7, 29])
        self.assertEqual(rows["dt_min"].iloc[1], 0)
        self.assertEqual(summary.loc[1, "duration_min"], 10)

    def test_empty_typed_input(self):
        rows, summary = segment_vessel(track([], []))
        self.assertTrue(rows.empty)
        self.assertTrue(summary.empty)
        self.assertIn("journey_id", rows.columns)

    def test_unsorted_or_missing_timestamps_rejected(self):
        with self.assertRaisesRegex(ValueError, "sorted"):
            segment_vessel(track([10, 0], [3, 3]))
        frame = track([0, 10], [3, 3])
        frame.loc[0, TIMESTAMP] = pd.NaT
        with self.assertRaisesRegex(ValueError, "datetimes"):
            segment_vessel(frame)

    def test_invalid_speeds_rejected(self):
        for speed in [float("nan"), float("inf"), -0.5]:
            with self.subTest(speed=speed):
                with self.assertRaisesRegex(ValueError, "SOG"):
                    segment_vessel(track([0], [speed]))

    def test_mixed_vessels_rejected(self):
        frame = track([0, 10], [3, 3])
        frame.loc[1, "MMSI"] = "000000002"
        with self.assertRaisesRegex(ValueError, "one vessel"):
            segment_vessel(frame)

    def test_missing_columns_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            segment_vessel(pd.DataFrame({"SOG": [3.0]}))


if __name__ == "__main__":
    unittest.main()
