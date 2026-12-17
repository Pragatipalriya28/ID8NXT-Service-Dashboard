# Stackview Service Usage Dashboard

A beginner-friendly Flask and Chart.js dashboard for the supplied service usage data.

## Requirements

- Python 3.10 or newer
- Internet access in the browser for Chart.js and web fonts (loaded from public CDNs)

## Run with one command (Windows)

Double-click `run.bat`, or run it from PowerShell:

```powershell
.\run.bat
```

The script installs Flask from `requirements.txt` and starts the app at http://127.0.0.1:5000. For a manual setup, run `python -m pip install -r requirements.txt`, then `python app.py`.

## API

- `GET /api/usage` returns services, summary KPIs, daily totals, record counts, and data quality issues.
- `GET /api/usage?service=search` returns the same summary filtered to one service.

## Data handling decisions

The source is a JSON array with one record per service and day. Required fields are `date`, `service`, `region`, `requests`, `errors`, and `cost_usd`; `p95_ms` is optional for usage totals. Invalid required values are reported and the row is excluded. Repeated date/service rows are reported and later rows excluded; service matching is case-insensitive so capitalization variants are caught. Missing or invalid optional latency is reported but does not discard usable request, error, or cost values. No replacement values are invented. The dashboard displays issue details and the number of rows included in totals.

## Tests

Run `python -m unittest discover -s tests`.

