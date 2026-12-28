# Contributing

Contributions to AIS trajectory analysis are welcome. Open an issue describing the problem, expected behavior, and a minimal reproducible example before proposing substantial changes.

## Development workflow

1. Clone the repository and install dependencies from `requirements.txt` in a virtual environment.
2. Create a feature branch and make a focused change.
3. Run the standalone regression suite from the repository root with `python -m unittest discover -s tests -v`. For the tested Python 3.12 dependency baseline, install `requirements-test.txt`. If changing notebook behavior, also run the relevant notebook cells using data you are authorized to use. Record the Python version, input schema, and parameters.
4. Check timestamp ordering, invalid coordinates, missing speeds, and journey boundaries where relevant.
5. Submit a pull request explaining the change, validation performed, and remaining limitations.

## Data and research integrity

Do not commit restricted AIS datasets, credentials, or confidential research outputs. Prefer small synthetic examples for bug reports. Clearly distinguish observed vessel positions from inferred movement or stops. Report changes to thresholds and their effect on results. Check applicable data and code licensing before redistributing material.
