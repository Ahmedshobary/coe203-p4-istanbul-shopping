# COE203 Project 4: Online Retail II

This project cleans invoice lines from the first worksheet of a UK-based online
retailer’s dataset and presents the results in a local browser dashboard.
Scope: 1 December 2009 through 9 December 2010, 525,461 input rows.

## Run

Requires Python 3.10 or newer. Download and unzip the original spreadsheet from
[UCI Online Retail II](https://doi.org/10.24432/C5CG6D). The workbook is not bundled.
Open a terminal in this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py /path/to/online_retail_II.xlsx --db retail.sqlite
python dashboard.py --db retail.sqlite
```

Open http://127.0.0.1:8000. Filter by country or exclude exact repeats to compare
totals. The Cleaning pipeline page lists issue counts and fixes. A dashboard
notice highlights weak buyer-ID coverage when at least 15% of filtered sales
lines lack an ID. The notice is local to the dashboard; it sends no emails.
The dashboard is bound to this computer only.

```bash
python -m unittest -v
```

Optional column/row subset example:

```bash
python -m pip install -r requirements-parquet.txt
python pipeline.py /path/to/online_retail_II.xlsx --db retail.sqlite --parquet retail.parquet
python parquet_subset.py retail.parquet --country "United Kingdom" --month 2010-11
```

- `pipeline.py`: pandas cleaning, issue counts and SQLite storage.
- `dashboard.py`: read-only SQLite queries, filters, notices and Matplotlib charts.
- `CLEANING_REPORT.md`: observed issues, decisions and reconciliation.
- `test_project.py`: synthetic cases plus Excel-to-SQLite-to-HTTP tests.

- [`contributions/`](contributions/): individual contribution statement and two cleaning examples.

Data: Daqing Chen, *Online Retail II*, UCI Machine Learning Repository,
[DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), CC BY 4.0.
The pipeline changes formatting, classifies lines and adds derived columns.
AI assisted in drafting the implementation and slides.
