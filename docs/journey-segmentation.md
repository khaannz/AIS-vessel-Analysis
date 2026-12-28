# Reproducible journey segmentation

The standalone `ais_journey.segment_vessel` function is a direct extraction of the notebook's journey-segmentation cell for **one** prepared vessel. It does not replace or edit the notebook.

## Command-line example

The standalone workflow combines the CSV preflight check, explicit vessel selection and the notebook-derived segmentation function. It runs locally without the notebook, maps or private research data.

From the repository root in a Python 3.12 environment:

```bash
python -m pip install -r requirements-test.txt
python ais_analyze.py examples/synthetic_ais.csv --mmsi 000000001 --timestamp-format "%Y-%m-%d %H:%M:%S"
python -m unittest discover -s tests -v
```

The example yields four observations, one journey, one stop observation and three moving observations. Compare the JSON report with [the expected output](../examples/synthetic_journey_expected.json); an end-to-end regression test checks this automatically.

The command requires the full input CSV to pass the preflight checker, even for observations of other vessels. It is intentionally strict and does not silently remove bad records. Select an MMSI as a nine-digit string (leading zeros preserved). Use the actual source timestamp format; the selected timestamps must be representable as one pandas datetime dtype. A consistent explicit UTC offset is preserved, but mixed offsets require source normalization before running the CLI. No time zone is inferred or assigned. The selected track is sorted chronologically, preserving input order for equal timestamps. The existing notebook's exploratory data filtering and vessel-selection behavior is unchanged.

Output includes observation counts, state counts, segment start/end times, elapsed minutes, mean raw speed and qualifying journey IDs (null otherwise). Numeric summaries are rounded to six decimal places for serialization only; segmentation decisions use the original values. The workflow validates every CSV record and retains only the selected vessel's parsed timestamps, MMSI strings and numeric speeds in a single pass. It never reparses the file with a second CSV parser or reports a partial result when preflight fails. The selected track is still held in memory for sorting and segmentation; this is not a streaming segmentation engine.

Exit codes: 0 = success; 1 = invalid input/preflight failure or selected vessel not found; 2 = input/read error (also command-line argument errors from argparse). On failure, no partial JSON report is printed.

## Run the synthetic example in Python

From the repository root, with pandas and NumPy installed:

```python
import pandas as pd
from ais_journey import segment_vessel

data = pd.read_csv("examples/synthetic_ais.csv", dtype={"MMSI": str})
data["# Timestamp"] = pd.to_datetime(
    data["# Timestamp"], format="%Y-%m-%d %H:%M:%S"
)
track = data[data["MMSI"] == "000000001"].sort_values(
    "# Timestamp", kind="stable"
)
rows, segments = segment_vessel(track)
print(rows[["# Timestamp", "SOG", "SOG_smooth", "state", "segment_id", "journey_id"]])
print(segments)
```

Expected results for fictional vessel A (smoothed values rounded for display):

| Time | Raw SOG (kn) | Smoothed SOG (kn) | State | Segment | Journey |
| --- | ---: | ---: | --- | ---: | ---: |
| 10:00 | 0.2 | 0.200 | stop | 1 | — |
| 10:05 | 4.0 | 2.100 | moving | 2 | 1 |
| 10:20 | 5.0 | 3.067 | moving | 2 | 1 |
| 10:35 | 0.1 | 2.325 | moving | 2 | 1 |

The moving segment has a duration of 30 minutes and a raw mean speed of approximately 3.033 knots. It therefore qualifies as one journey. The second fictional vessel has one stop observation and no journey.

## Exact semantics

- Input: one vessel, monotonically nondecreasing parsed timestamps, finite nonnegative numeric SOG. Equal timestamps are allowed in input order. Reject invalid or mixed-vessel input rather than silently dropping, sorting or correcting rows. If MMSI is omitted, the caller must ensure the track belongs to one vessel.
- Speed is a trailing average of at most five **observations**, not a five-minute average.
- A smoothed speed strictly below 1 knot is classified as a stop. A time difference strictly above 30 minutes overrides this as a gap; a gap of exactly 30 minutes does not.
- Each change in state starts a new segment. The rolling mean is not reset at a gap; this is intentional parity with the original notebook, not a new research decision.
- For a moving segment, the mean of the **raw** speeds must be at least 3 knots and the elapsed time between first and last observation at least 10 minutes. IDs start at 1 per vessel; non-journey rows have a missing ID.
- The function returns an annotated copy and the segment-level summary, and recomputes elapsed minutes from timestamps.

## Validation and limitations

Run `python -m unittest discover -s tests -v`. The tests cover the fictional input, exact threshold boundaries, reporting gaps, rolling-window behavior, duplicates, empty data and invalid inputs. Coordinate checks and removal of (0,0) values are upstream tasks; the segmenter does not use position. The example verifies the algorithm, not actual port operations, berth occupancy or real-world journey detection accuracy.

The final low-speed observation in vessel A remains classified as moving because of smoothing. This illustrates why these heuristic states should not be equated with observed vessel mooring or departure times. Reporting gaps and irregular intervals can bias the inferred journeys.

Tested on Python 3.12.16, pandas 2.2.3 and NumPy 2.3.5. At extraction, a local comparison against the original notebook cell matched both returned tables exactly for 252 fictional tracks (the two example vessels plus 250 seeded randomized tracks containing duplicate timestamps, threshold speeds and reporting gaps; seed 20261228). This checks parity on those cases only. The distance, mapping and end-to-end notebook stages were not executed.

The regression suite also reads the existing notebook's source and executes only its segmentation cell against two synthetic fixture vessels and 32 deterministic seeded tracks. It compares both annotated rows and segment summaries exactly with the extracted function. If the cell is renamed or changed, review both implementations together. This does not execute the rest of the notebook or use research data.
