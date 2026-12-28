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
    # Numeric AIS fields use ordinary decimal/scientific notation, not digit grouping.
    if not value.isascii() or "_" in value:
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _scan_csv(path, timestamp_format=None, selected_mmsi=None):
    """Validate all records and optionally retain parsed rows for one vessel."""
    issues = Counter()
    rows = 0
    selected = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = next(reader, [])
        if any("\x00" in name for name in columns):
            raise csv.Error("NUL byte in CSV header")
        missing = [column for column in REQUIRED_COLUMNS if column not in columns]
        duplicates = sorted(name for name, count in Counter(columns).items() if count > 1)
        if not missing and not duplicates:
            for fields in reader:
                if not fields:  # Skip empty lines, as DictReader does.
                    continue
                rows += 1
                if any("\x00" in field for field in fields):
                    raise csv.Error(f"NUL byte in CSV record ending on line {reader.line_num}")
                if len(fields) != len(columns):
                    issues["malformed_row"] += 1
                    continue
                row = dict(zip(columns, fields))
                stamp = row["# Timestamp"].strip()
                parsed_stamp = None
                if not stamp:
                    issues["missing_timestamp"] += 1
                elif timestamp_format is not None:
                    try:
                        parsed_stamp = datetime.strptime(stamp, timestamp_format)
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
                if selected_mmsi is not None and mmsi == selected_mmsi:
                    selected.append((parsed_stamp, mmsi, sog))
    report = {
        "rows_checked": rows,
        "missing_columns": missing,
        "duplicate_columns": duplicates,
        "issues": dict(sorted(issues.items())),
        "timestamp_format": timestamp_format,
        "ok": bool(rows) and not missing and not duplicates and not issues,
    }
    # Never hand partial/invalid observations to the analysis stage.
    return report, selected if report["ok"] else []


def inspect_csv(path, timestamp_format=None):
    """Return row counts and issue counts; never infer ambiguous date formats.

    Counts can overlap: a row may have more than one problem. The zero-coordinate
    convention matches the existing notebook's filter, not a universal AIS rule.
    Structurally unreadable CSVs raise csv.Error; no partial report is returned.
    """
    report, _ = _scan_csv(path, timestamp_format)
    return report


def read_vessel_csv(path, mmsi, timestamp_format):
    """Return (preflight report, selected (datetime, MMSI, SOG) observations).

    Use the same parsed values as preflight in a single pass. All records must
    pass validation; an unsuccessful report has an empty observation list.
    """
    if not timestamp_format:
        raise ValueError("An explicit timestamp format is required")
    return _scan_csv(path, timestamp_format, selected_mmsi=mmsi)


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
