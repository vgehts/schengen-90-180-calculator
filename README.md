# Schengen 90/180 Calculator

A Python desktop chart for planning short stays under the Schengen rolling 90/180-day rule. It counts arrival and departure days, avoids double-counting overlapping stays, and shows a daily rolling total, a 90-day threshold and interactive hover details.

## Installation

Requires Python 3 and a graphical desktop with an interactive Matplotlib backend.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Linux Mint, if needed, install `python3-venv` and `python3-tk` with apt before creating the environment. On Windows activate with `.venv\Scripts\activate` instead.

## Usage

```bash
python schengen_tracker.py
python schengen_tracker.py examples/scenario_2.csv
python schengen_tracker.py --help
```

The default CSV is `schengen_trips.csv`. Alternate paths are relative to the script directory or absolute. Use two comma-separated dates per line, in MM/DD/YYYY format, without a header:

```csv
01/10/2027,01/20/2027
03/01/2027,05/13/2027
```

The chart spans the first day of the earliest trip month through the first day of the month following the latest trip. Hover over the blue line for the date, window start, used days, remaining allowance and location. The red line marks 90 days. Negative remaining days indicate a rolling total above 90; being outside Schengen is not itself an overstay.

The bundled dates are fictional examples. Keep personal travel files in `private/` or name them `local_*.csv` to exclude them from Git.

## Calculation and limitations

Each calendar day is marked 1 if any supplied trip includes it, otherwise 0. The rolling sum includes the current day and preceding 179 days. Supply all relevant short-stay history; omitted stays are treated as days outside Schengen. This is a planning aid, not an official determination of entry eligibility. Visa and residence-permit exceptions are not modeled.

## Output
![Running this in a linux terminal window will produce a line graph in a separate window along with trip information in the terminal window.](images/schengen-90-180-calculator.png)

## License

This project is licensed under the MIT License. See the
[LICENSE](LICENSE) file for details.
