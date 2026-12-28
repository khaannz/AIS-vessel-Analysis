# Input data and preflight checks

The current notebook reads the following exact, case-sensitive CSV columns:

| Column | Meaning / expected representation |
| --- | --- |
| # Timestamp | Observation time. Verify the source date format and time zone before analysis. |
| MMSI | Vessel identifier, normally represented as nine digits. Preserve leading zeros. |
| Latitude / Longitude | Decimal degrees. |
| SOG | Speed over ground, in knots. |
| COG / Heading | Course over ground / heading, in degrees. |
| Navigational status | Reported navigation status. |
| Name | Reported vessel name. |
| Ship type | Reported vessel type. |

Run the standard-library-only preflight checker from the repository root before using the notebook:

```bash
python ais_csv_check.py examples/synthetic_ais.csv --timestamp-format "%Y-%m-%d %H:%M:%S"
python -m unittest discover -s tests -v
```

The deliberately fictional example contains five AIS-like observations. It is designed to test input parsing and the [standalone journey heuristic](journey-segmentation.md), **not** to represent a real vessel or validate maritime performance. Its identifiers and coordinates are synthetic.

For your own data, replace the example path and supply the correct timestamp format if known. Without that option, the checker only checks the presence of timestamps, not whether they are parseable. It reports duplicate/missing column names, malformed record lengths, missing or unparseable timestamps when configured, malformed identifier strings, non-finite/out-of-range coordinates, zero positions (as filtered by the current notebook), and negative or non-finite speeds. A row can contribute to multiple categories.

The checker and standalone journey CLI use the same standard-library CSV parser. Input is UTF-8 (a BOM is accepted), and quoted fields may contain commas or newlines. Every nonblank record must contain exactly the number of fields declared in the header, including any extra columns; a present but empty extra field is allowed. NUL bytes in headers or records and CSV quoting errors detected by the parser are read errors rather than partial reports. Numeric coordinates and speed use finite ASCII decimal/scientific notation (no digit separators). These checks avoid silent disagreements between validation and vessel selection.

Exit codes: 0 = no reported checks failed and at least one row was checked; 1 = issues, missing/duplicate headers, or no rows; 2 = input/read error. This is intentionally a preflight check, not a full AIS standard or scientific validity check. It does not infer a time zone, remove rows, resolve duplicates, validate other fields or classify vessel behavior. The notebook itself remains unchanged.
