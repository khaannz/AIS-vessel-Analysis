# AIS Vessel Trajectory Analysis

This project analyzes Automatic Identification System (AIS) data to understand vessel movement patterns and identify distinct journeys.

## 📁 Project Structure

```
├── Notebook/
│   ├── ais_data_analysis.ipynb    # Main analysis notebook
│   └── vessel_map.html           # Interactive vessel map (generated)
├── ais_csv_check.py              # CSV preflight validation
├── examples/synthetic_ais.csv     # Fictional input fixture
├── tests/test_ais_csv_check.py    # Automated unit tests
├── docs/input-data.md            # Input schema and validation guide
├── requirements.txt              # Python dependencies
├── .gitignore                   # Git ignore rules
├── CONTRIBUTING.md              # Contribution and data handling guidelines
├── ROADMAP.md                   # Planned development milestones
└── Readme.md                    # This file
```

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
   Replace the example path with your authorized dataset. See [the input data guide](docs/input-data.md) for the exact CSV fields, timestamp assumptions, limitations and exit codes. The synthetic fixture checks the preflight tool only.

6. **Run the analysis**
   ```bash
   jupyter notebook Notebook/ais_data_analysis.ipynb
   ```

## 📊 What This Analysis Does

### Journey Segmentation
- **Stops**: When vessel speed < 1 knot (docking, anchored)
- **Moving**: When vessel is in motion
- **Journeys**: High-speed transits (≥3 knots, ≥10 minutes)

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

## 🤝 Contributing

This is a research prototype for maritime data analysis. Suggestions and reproducible bug reports are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes and see [ROADMAP.md](ROADMAP.md) for planned development.

## Interpretation and limitations

Speed thresholds are heuristic: a low reported speed alone does not establish that a vessel is alongside a berth. AIS position errors, irregular reporting intervals and missing observations can affect inferred stops, distances and journey boundaries. Journey detection in the current notebook should not be treated as a validated measure of berth or terminal utilization. The research roadmap separates these proposed extensions from existing functionality.

For reproducible results, record the source and date range of your authorized AIS data, Python and package versions, and any changed thresholds. Generated maps are derived outputs and may need to be regenerated locally. The repository does not distribute the input dataset.

## 📝 Notes

- Data files are not included in the repository (see `.gitignore`)
- Virtual environments are excluded from version control
- Generated maps are saved as HTML files for easy sharing

