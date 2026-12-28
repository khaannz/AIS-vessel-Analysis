# Reproducible journey segmentation

The standalone `ais_journey.segment_vessel` function is a direct extraction of the notebook's journey-segmentation cell for **one** prepared vessel. It does not replace or edit the notebook.

## Run the synthetic example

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
