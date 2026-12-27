# Development roadmap

The current repository documents a notebook-based AIS trajectory analysis prototype. The following items are planned work, not claims of completed functionality.

## Reproducibility
- [ ] Document required CSV columns, units, timestamp conventions and data provenance.
- [ ] Add a small synthetic AIS fixture and expected journey outputs.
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
