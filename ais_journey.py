"""Reusable implementation of the notebook's single-vessel journey heuristic."""
import numpy as np
import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

STOP_SPEED = 1.0       # knots, applied to rolling mean
JOURNEY_SPEED = 3.0    # knots, applied to segment's raw mean speed
GAP_TIME = 30         # minutes, strictly greater than
MIN_JOURNEY_TIME = 10 # minutes, inclusive
SMOOTH_WINDOW = 5     # observations, not minutes
TIMESTAMP = "# Timestamp"


def segment_vessel(vessel):
    """Return (annotated copy, segment summary) for an already cleaned vessel.

    Match the notebook's journey-segmentation cell, including gap priority,
    trailing rolling mean across gaps and inclusive journey thresholds. Rows
    must belong to one vessel, be sorted chronologically, have parsed datetimes
    and have finite nonnegative numeric SOG. Equal timestamps are accepted in
    caller-provided order. No sorting, row removal or coordinate filtering is
    performed here; those are upstream responsibilities.

    When present, MMSI must identify a single vessel. Empty, correctly typed
    frames return empty results. The source frame is not modified.
    """
    required = {TIMESTAMP, "SOG"}
    missing = required.difference(vessel.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if not vessel.columns.is_unique:
        raise ValueError("Column names must be unique")
    timestamps = vessel[TIMESTAMP]
    speed = vessel["SOG"]
    if not is_datetime64_any_dtype(timestamps.dtype) or timestamps.isna().any():
        raise ValueError("Timestamps must be parsed datetimes without missing values")
    if not timestamps.is_monotonic_increasing:
        raise ValueError("Timestamps must be sorted in nondecreasing order")
    if (not is_numeric_dtype(speed.dtype) or speed.isna().any()
            or not np.isfinite(speed).all() or (speed < 0).any()):
        raise ValueError("SOG must contain finite nonnegative numeric values")
    if "MMSI" in vessel and (vessel["MMSI"].isna().any() or vessel["MMSI"].nunique() > 1):
        raise ValueError("Input must contain only one vessel with a known MMSI")

    rows = vessel.copy()
    rows["dt_min"] = rows[TIMESTAMP].diff().dt.total_seconds() / 60
    rows["SOG_smooth"] = rows["SOG"].rolling(window=SMOOTH_WINDOW, min_periods=1).mean()
    rows["state"] = "moving"
    rows.loc[rows["SOG_smooth"] < STOP_SPEED, "state"] = "stop"
    rows.loc[rows["dt_min"] > GAP_TIME, "state"] = "gap"

    rows["segment_id"] = (rows["state"] != rows["state"].shift()).cumsum()
    stats = rows.groupby("segment_id").agg({
        "state": "first",
        "SOG": "mean",
        TIMESTAMP: ["min", "max"],
    })
    stats.columns = ["state", "avg_speed", "start_time", "end_time"]
    stats["duration_min"] = (stats["end_time"] - stats["start_time"]).dt.total_seconds() / 60
    journeys = stats[
        (stats["state"] == "moving")
        & (stats["avg_speed"] >= JOURNEY_SPEED)
        & (stats["duration_min"] >= MIN_JOURNEY_TIME)
    ].index
    journey_map = {seg_id: i + 1 for i, seg_id in enumerate(journeys)}
    rows["journey_id"] = rows["segment_id"].map(journey_map)
    rows["journey_id"] = np.where(rows["state"] == "moving", rows["journey_id"], np.nan)
    return rows, stats
