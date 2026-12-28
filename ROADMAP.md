# Development roadmap

The current repository documents a notebook-based AIS trajectory analysis prototype. The following items are planned work, not claims of completed functionality.

## Reproducibility
- [x] Document the required CSV header, units and timestamp-format assumptions in [the input data guide](docs/input-data.md).
- [x] Add an independent preflight checker with a synthetic CSV and regression tests.
- [ ] Document the provenance and exact timezone of individual research datasets.
- [x] Add expected journey segmentation outputs for the synthetic AIS fixture in [the journey guide](docs/journey-segmentation.md).
- [x] Provide a strict, executable CSV-to-journey workflow and compare its output with a committed synthetic report.
- [x] Configure a GitHub Actions workflow for standalone regression tests and the synthetic CLI report.
- [x] Verify a successful hosted CI run ([31 tests and synthetic CLI check](https://github.com/khaannz/AIS-vessel-Analysis/actions/runs/52301574124)).
- [x] Record tested Python, pandas and NumPy versions for the standalone validation and segmentation tests.
- [ ] Verify and record the full notebook environment.

## Reliability
- [x] Extract the notebook's single-vessel journey segmentation into an independently testable function (notebook unchanged).
- [x] Regression-test speed and duration thresholds, duplicate timestamps, invalid CSV positions and gap handling on synthetic data.
- [x] Add an automated comparison with the actual notebook segmentation cell on 34 fictional tracks.
- [x] Share CSV parsing between preflight and journey analysis; regression-test malformed records, NUL headers, quoted fields and vessel selection.
- [ ] Validate the complete notebook pipeline on authorized data, including missing observations and invalid coordinates.
- [x] Demonstrate reporting-gap and observation-frequency sensitivity on reproducible synthetic tracks ([stress example](docs/reporting-gap-sensitivity.md)).
- [ ] Evaluate sensitivity to alternative segmentation thresholds and representative reporting patterns on authorized data.

## Maritime research extensions
- [ ] Investigate berth and terminal geometry matching.
- [ ] Validate cargo vessel classification and berth stay inference.
- [ ] Evaluate length-time utilization metrics with documented assumptions.

## Public release readiness
- [ ] Confirm rights to redistribute code and example data and select an appropriate license.
- [x] Document standalone workflow limitations and provide a reproducible synthetic example.
- [ ] Document full notebook and research-data reproduction requirements.
