# Sensitivity to AIS reporting gaps

The notebook's journey heuristic depends on observation spacing and the speed values that happen to be reported. This **synthetic stress example** holds the algorithm and the underlying speed profile fixed, then removes observations. It demonstrates how missing reports can change the inferred journeys; it is not a measurement of real vessel behavior or port utilization.

## Reproduce

From the repository root in the tested Python 3.12 environment:

```bash
python -m pip install -r requirements-test.txt
python -m examples.reporting_gap_sensitivity
python -m unittest discover -s tests -v
```

The example calls the existing `ais_journey.segment_vessel` function, without changing its thresholds. The regression test compares its JSON output to [the committed expected report](../examples/reporting_gap_expected.json). No real AIS data, coordinates, or notebook execution are needed for this example.

## Design

Both fictional profiles cover elapsed minutes 0–120 and begin with observations every five minutes (25 observations):

- **Constant motion:** all observations report 4 knots.
- **Stop–move–stop:** speed is 4 knots at minutes 25–85 inclusive, and 0 knots otherwise.

The experiment retains observations at regular 5-, 15-, 30-, and 40-minute cadences (including both endpoints). A fifth scenario removes only observations strictly between minutes 30 and 70, leaving a single 40-minute reporting gap. It does not interpolate, regenerate speed values, or adjust the thresholds.

## Expected results

| Profile | Sampling | Observations | Gap observations | Journeys | Qualifying journey spans (elapsed min) |
| --- | --- | ---: | ---: | ---: | --- |
| Constant motion | 5 min | 25 | 0 | 1 | 0–120 |
| Constant motion | 15 min | 9 | 0 | 1 | 0–120 |
| Constant motion | 30 min | 5 | 0 | 1 | 0–120 |
| Constant motion | 40 min | 4 | 3 | 0 | — |
| Constant motion | Local outage | 18 | 1 | 2 | 0–30, 75–120 |
| Stop–move–stop | 5 min | 25 | 0 | 1 | 30–100 |
| Stop–move–stop | 15 min | 9 | 0 | 0 | — |
| Stop–move–stop | 30 min | 5 | 0 | 0 | — |
| Stop–move–stop | 40 min | 4 | 3 | 0 | — |
| Stop–move–stop | Local outage | 18 | 1 | 0 | — |

A gap observation is a **row** classified as `gap`, not a duration or count of missing messages. Journey spans are first-to-last observed times within qualifying moving segments; `journey_elapsed_min` sums those spans, not inferred time spent underway.

## Interpretation

- For constant motion, 30-minute spacing preserves one qualifying journey, whereas 40-minute spacing produces no qualifying journey because the gap rule overrides speed at every observation after the first.
- The same constant-motion profile with a single outage produces two qualifying journeys instead of one. The resumed observation at minute 70 is classified as a gap; the next moving segment starts at minute 75.
- For the stop–move–stop profile, even 15-minute sampling (no gap state) eliminates the qualifying journey. At five-minute spacing the moving segment spans minutes 30–100 with a raw mean speed of 3.2 knots. At 15-minute spacing it spans minutes 30–120 with a mean of about 2.29 knots, below the 3-knot journey threshold. This illustrates both the observation-count rolling window and the raw-mean speed filter.

These are deliberately chosen examples, not estimates of detection accuracy or typical AIS loss rates. They demonstrate that observed journey counts and boundaries are not invariant to missing data. Future sensitivity work should compare alternative thresholds and realistic reporting patterns against independently validated, authorized vessel tracks. No alternative threshold or missing-data rule is recommended here.
