"""Check notebook-compatible AIS CSV input without modifying the source file."""
import argparse
import csv
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path

REQUIRED_COLUMNS = (
    "# Timestamp", "MMSI", "Latitude", "Longitude", "SOG", "COG",
    "Heading", "Navigational status", "Name", "Ship type",
)


def _number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def inspect_csv(path, timestamp_format=None):
    """Return row counts and issue counts; never infer ambiguous date formats.

    Counts can overlap: a row may have more than one problem. The zero-coordinate
    convention matches the existing notebook's filter, not a universal AIS rule.
    """
    issues = Counter()
    rows = 0
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames or []
        missing = [column for column in REQUIRED_COLUMNS if column not in columns]
        duplicates = sorted(name for name, count in Counter(columns).items() if count > 1)
        if not missing and not duplicates:
            for row in reader:
                rows += 1
                if None in row or any(row[column] is None for column in REQUIRED_COLUMNS):
                    issues["malformed_row"] += 1
                    continue
                stamp = row["# Timestamp"].strip()
                if not stamp:
                    issues["missing_timestamp"] += 1
                elif timestamp_format is not None:
                    try:
                        datetime.strptime(stamp, timestamp_format)
                    except ValueError:
                        issues["invalid_timestamp"] += 1
                mmsi = row["MMSI"].strip()
                if len(mmsi) != 9 or not mmsi.isascii() or not mmsi.isdigit():
                    issues["invalid_mmsi_format"] += 1
                lat, lon = _number(row["Latitude"]), _number(row["Longitude"])
                if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    issues["invalid_position"] += 1
                elif lat == 0 and lon == 0:
                    issues["zero_position"] += 1
                sog = _number(row["SOG"])
                if sog is None or sog < 0:
                    issues["invalid_speed"] += 1
    return {
        "rows_checked": rows,
        "missing_columns": missing,
        "duplicate_columns": duplicates,
        "issues": dict(sorted(issues.items())),
        "timestamp_format": timestamp_format,
        "ok": bool(rows) and not missing and not duplicates and not issues,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--timestamp-format", help="Explicit datetime.strptime format; omit to check only timestamp presence.")
    args = parser.parse_args()
    try:
        result = inspect_csv(args.csv_path, args.timestamp_format)
    except (OSError, UnicodeError, csv.Error) as exc:
        parser.exit(2, f"Could not inspect CSV: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
