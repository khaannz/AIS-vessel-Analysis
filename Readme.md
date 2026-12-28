# AIS Vessel Trajectory Analysis

This project analyzes Automatic Identification System (AIS) data to understand vessel movement patterns and identify distinct journeys.

## 📁 Project Structure

```
├── Notebook/
│   ├── ais_data_analysis.ipynb    # Main analysis notebook
│   └── vessel_map.html           # Interactive vessel map (generated)
├── ais_csv_check.py              # CSV preflight validation
├── ais_journey.py                # Reusable journey segmentation
├── ais_analyze.py                # Strict CSV-to-journey-report command
├── examples/                     # Fictional input and expected report
├── tests/                        # CSV, journey and notebook-parity tests
├── .github/workflows/            # Standalone GitHub Actions workflow
├── docs/                         # Input and journey validation guides
├── requirements.txt              # Full notebook dependencies
├── requirements-test.txt         # Tested standalone dependency baseline
├── .gitignore                   # Git ignore rules
├── CONTRIBUTING.md              # Contribution and data handling guidelines
├── ROADMAP.md                   # Planned development milestones
└── Readme.md                    # This file
```

## Quick standalone example (no notebook)

In a Python 3.12 virtual environment, run:

```bash
python -m pip install -r requirements-test.txt
python ais_analyze.py examples/synthetic_ais.csv --mmsi 000000001 --timestamp-format "%Y-%m-%d %H:%M:%S"
python -m unittest discover -s tests -v
```

Expected: four observations, one qualifying journey and two segments. See [the complete expected report](examples/synthetic_journey_expected.json) and [input/CLI limitations](docs/journey-segmentation.md). The fixture is fictional; this is a software regression example, not a berth-utilization result. The standalone command validates and selects the vessel with a single CSV parser, rejecting malformed records instead of analyzing partially validated input.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Jupyter Notebook/Lab

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/khaannz/AIS-vessel-Analysis.git
   cd AIS-vessel-Analysis
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # source .venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Get the data**
   - Place your AIS CSV file in `data/aisdk-2025-03-01.csv`
   - Or update the file path in the notebook

5. **Check the input format** (optional, recommended)
   ```bash
   python ais_csv_check.py examples/synthetic_ais.csv --timestamp-format "%Y-%m-%d %H:%M:%S"
   python -m unittest discover -s tests -v
   ```
   Replace the example path with your authorized dataset. See [the input data guide](docs/input-data.md) for the exact CSV fields, timestamp assumptions, limitations and exit codes. The synthetic fixture checks the preflight tool and the standalone segmentation example.

6. **Run the analysis**
   ```bash
   jupyter notebook Notebook/ais_data_analysis.ipynb
   ```

## 📊 What This Analysis Does

### Journey Segmentation
- **Stops**: Smoothed speed below 1 knot; this is a heuristic state, not proof of docking.
- **Moving**: Default state when the stop threshold is not met.
- **Gaps**: Time since the previous observation exceeds 30 minutes; this overrides the speed-based state.
- **Journeys**: Contiguous moving segments with mean raw speed ≥3 knots and elapsed duration ≥10 minutes.

The standalone [`ais_journey.py`](ais_journey.py) mirrors the notebook's segmentation cell for a single prepared vessel. See the [reproducible journey example](docs/journey-segmentation.md) for expected results, input requirements and threshold behavior. The original notebook is unchanged. The [reporting-gap sensitivity example](docs/reporting-gap-sensitivity.md) demonstrates how different observation frequencies and a local outage change inferred journey counts and boundaries, without changing the thresholds.

### Key Features
- ✅ Data quality checks and timestamp validation
- ✅ Invalid position filtering (removes 0,0 coordinates)
- ✅ Automatic journey ID assignment
- ✅ Geographic distance calculations using geopy
- ✅ Interactive folium maps with journey visualization
- ✅ Detailed journey analysis (duration, speed, distance)

### Outputs
- **Speed plots**: Vessel behavior over time
- **Interactive map**: Journey routes with start/end markers
- **Journey table**: Detailed metrics for each trip

## 🗺️ Map Features

The generated map shows:
- **Light blue line**: Complete vessel track
- **Colored lines**: Individual journeys (red, green, purple, etc.)
- **Green markers**: Journey start points with timestamps
- **Red markers**: Journey end points with timestamps  
- **Orange circles**: Stop locations sized by duration

## 📋 Requirements

See `requirements.txt` for complete list:
- pandas: Data manipulation
- numpy: Numerical operations
- matplotlib: Basic plotting
- folium: Interactive maps
- geopy: Geographic distance calculations

## Tests

Run `python -m unittest discover -s tests -v` from the repository root. The CSV tests use the Python standard library; the journey and command-line tests also need pandas and NumPy. `requirements-test.txt` pins those two packages to the tested versions (not a complete transitive dependency lock). See [validation and limitations](docs/journey-segmentation.md) for the verified versions and scope.

The [standalone CI workflow](.github/workflows/standalone-tests.yml) is configured for pushes to `main`, pull requests and manual runs on Python 3.12. It runs the regression suite and synthetic command-line example without external AIS data. See [GitHub Actions](https://github.com/khaannz/AIS-vessel-Analysis/actions) for actual run status.

## 🤝 Contributing

This is a research prototype for maritime data analysis. Suggestions and reproducible bug reports are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes and see [ROADMAP.md](ROADMAP.md) for planned development.

## Interpretation and limitations

Speed thresholds are heuristic: a low reported speed alone does not establish that a vessel is alongside a berth. AIS position errors, irregular reporting intervals and missing observations can affect inferred stops, distances and journey boundaries. Journey detection in the current notebook should not be treated as a validated measure of berth or terminal utilization. The research roadmap separates these proposed extensions from existing functionality.

For reproducible results, record the source and date range of your authorized AIS data, Python and package versions, and any changed thresholds. Generated maps are derived outputs and may need to be regenerated locally. The repository does not distribute the input dataset.

## 📝 Notes

- Data files are not included in the repository (see `.gitignore`)
- Virtual environments are excluded from version control
- Generated maps are saved as HTML files for easy sharing

