# Development roadmap

The current repository documents a notebook-based AIS trajectory analysis prototype. The following items are planned work, not claims of completed functionality.

## Reproducibility
- [x] Document the required CSV header, units and timestamp-format assumptions in [the input data guide](docs/input-data.md).
- [x] Add an independent preflight checker with a synthetic CSV and regression tests.
- [ ] Document the provenance and exact timezone of individual research datasets.
- [ ] Add expected journey segmentation outputs for the synthetic AIS fixture.
- [ ] Record tested Python and dependency versions.

## Reliability
- [ ] Extract journey segmentation into independently testable functions.
- [ ] Test speed thresholds, duplicate timestamps, invalid positions and missing observations.
- [ ] Evaluate sensitivity to reporting gaps and segmentation thresholds.

## Maritime research extensions
- [ ] Investigate berth and terminal geometry matching.
- [ ] Validate cargo vessel classification and berth stay inference.
- [ ] Evaluate length-time utilization metrics with documented assumptions.

## Public release readiness
- [ ] Confirm rights to redistribute code and example data and select an appropriate license.
- [ ] Document limitations and provide a reproducible example workflow.
