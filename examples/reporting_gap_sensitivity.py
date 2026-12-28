"""Reproduce the impact of missing observations on the fixed journey heuristic.

Run from the repository root: python -m examples.reporting_gap_sensitivity
All observations are generated here; no coordinates, real vessels or AIS files.
"""
import json

import pandas as pd

from ais_journey import TIMESTAMP, segment_vessel


START = pd.Timestamp("2026-01-01")
BASE_MINUTES = range(0, 121, 5)


def synthetic_track(profile):
    """Two deterministic speed profiles observed every five minutes."""
    if profile == "constant_motion":
        speeds = [4.0 for _ in BASE_MINUTES]
    elif profile == "stop_move_stop":
        speeds = [4.0 if 25 <= minute <= 85 else 0.0 for minute in BASE_MINUTES]
    else:
        raise ValueError(f"Unknown synthetic profile: {profile}")
    return pd.DataFrame({
        TIMESTAMP: START + pd.to_timedelta(list(BASE_MINUTES), unit="min"),
        "SOG": speeds,
    })


def summarize(track):
    """Return observation counts and qualifying segment spans in elapsed minutes."""
    rows, _ = segment_vessel(track)
    spans = []
    for _, journey_rows in rows.dropna(subset=["journey_id"]).groupby("journey_id"):
        start = (journey_rows[TIMESTAMP].min() - START).total_seconds() / 60
        end = (journey_rows[TIMESTAMP].max() - START).total_seconds() / 60
        spans.append([int(start), int(end)])
    counts = rows["state"].value_counts()
    return {
        "observations": len(rows),
        "max_interval_min": int(rows["dt_min"].max()),
        "state_counts": {
            state: int(counts.get(state, 0)) for state in ("stop", "moving", "gap")
        },
        "journeys": len(spans),
        "journey_spans_min": spans,
        "journey_elapsed_min": sum(end - start for start, end in spans),
    }


def build_report():
    """Compare the same underlying profiles under different observation losses."""
    report = []
    for profile in ("constant_motion", "stop_move_stop"):
        baseline = synthetic_track(profile)
        elapsed = (baseline[TIMESTAMP] - START).dt.total_seconds() / 60
        # All cadences retain both endpoints of the same two-hour track.
        cases = [
            (f"every_{interval}_min", baseline.loc[elapsed % interval == 0])
            for interval in (5, 15, 30, 40)
        ]
        # Remove observations strictly between minutes 30 and 70.
        cases.append(("local_outage", baseline.loc[~elapsed.between(30, 70, inclusive="neither")]))
        for sampling, track in cases:
            report.append({"profile": profile, "sampling": sampling, **summarize(track)})
    return {"scenarios": report}


if __name__ == "__main__":
    print(json.dumps(build_report(), indent=2, allow_nan=False))
