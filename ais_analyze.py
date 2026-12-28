"""Run strict CSV preflight and the notebook-derived single-vessel segmenter."""
import argparse
import csv
import json
import sys
from pathlib import Path

import pandas as pd

from ais_csv_check import inspect_csv
from ais_journey import TIMESTAMP, segment_vessel


def analyze_csv(path, mmsi, timestamp_format):
    """Return a JSON-compatible segment report; no data is modified or uploaded.

    This workflow is deliberately stricter than the exploratory notebook:
    the full CSV must pass preflight, and selection and timestamp format are
    explicit. Stable sorting preserves the source order of equal timestamps.
    """
    if not isinstance(mmsi, str) or len(mmsi) != 9 or not mmsi.isascii() or not mmsi.isdigit():
        raise ValueError("MMSI must be a nine-digit string")
    if not timestamp_format:
        raise ValueError("An explicit timestamp format is required")

    preflight = inspect_csv(path, timestamp_format)
    if not preflight["ok"]:
        raise ValueError("CSV preflight failed: " + json.dumps(preflight, sort_keys=True))

    source = pd.read_csv(
        path, usecols=[TIMESTAMP, "MMSI", "SOG"],
        dtype={TIMESTAMP: str, "MMSI": str}, encoding="utf-8-sig",
    )
    source["MMSI"] = source["MMSI"].str.strip()
    track = source.loc[source["MMSI"] == mmsi].copy()
    if track.empty:
        raise ValueError(f"No observations found for MMSI {mmsi}")
    track[TIMESTAMP] = pd.to_datetime(
        track[TIMESTAMP].str.strip(), format=timestamp_format, errors="raise"
    )
    track["SOG"] = pd.to_numeric(track["SOG"], errors="raise")
    track = track.sort_values(TIMESTAMP, kind="stable")

    annotated, stats = segment_vessel(track)
    journey_ids = annotated.groupby("segment_id")["journey_id"].first()
    counts = annotated["state"].value_counts()
    segment_counts = annotated["segment_id"].value_counts()
    segments = []
    for segment_id, record in stats.iterrows():
        journey = journey_ids.loc[segment_id]
        segments.append({
            "segment_id": int(segment_id),
            "state": record["state"],
            "observations": int(segment_counts.loc[segment_id]),
            "start_time": record["start_time"].isoformat(),
            "end_time": record["end_time"].isoformat(),
            "duration_min": round(float(record["duration_min"]), 6),
            "avg_speed_kn": round(float(record["avg_speed"]), 6),
            "journey_id": None if pd.isna(journey) else int(journey),
        })
    return {
        "mmsi": mmsi,
        "observations": len(annotated),
        "journeys": int(annotated["journey_id"].nunique()),
        "state_counts": {
            state: int(counts.get(state, 0)) for state in ("stop", "moving", "gap")
        },
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--mmsi", required=True, help="Nine-digit MMSI, including leading zeros")
    parser.add_argument("--timestamp-format", required=True, help="Explicit strptime format")
    args = parser.parse_args()
    try:
        report = analyze_csv(args.csv_path, args.mmsi, args.timestamp_format)
    except (OSError, UnicodeError, csv.Error, pd.errors.ParserError) as exc:
        print(f"Could not read CSV: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Analysis failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
