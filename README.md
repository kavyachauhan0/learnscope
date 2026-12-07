# LearnScope

**Understand how users participate, return and stay active over time.**

[Open the live app](https://learnscope.streamlit.app)

LearnScope turns user activity records into interactive analytics. Choose a sample dataset
or upload your own CSV to explore weekly participation, returning users and retention.

## Features

- Three synthetic samples: learning activity, fitness check-ins and gaming.
- Upload activity CSVs and map user ID, timestamp and optional activity-type columns.
- Analyse weekly active users, next-week returns, retention and changes in participation.
- Inspect the SQL behind each report and download the results.
- Export data for Tableau and view published sample dashboards in a separate tab once configured.

## Tech stack

- **Python, pandas:** data preparation and validation.
- **SQL, DuckDB:** in-memory analytics and retention calculations.
- **Streamlit, Plotly:** interactive dashboard and charts.
- **Tableau Public:** BI exports and optional embedded dashboards.
- **pytest, GitHub Actions:** automated testing and CI.

The repository also includes a separate [OULAD case study](docs/OULAD_CASE_STUDY.md)
using **dbt Core and Pandera** for a validated analytics warehouse.

## How it works

Choose or upload data, confirm its columns and observation dates, then explore the
SQL-generated reports and charts. Uploads need consistent user IDs and ISO timestamps;
files can contain up to 100,000 rows and must be no larger than 10 MiB.

## Run locally

Use Python **3.13**. From PowerShell:

```powershell
git clone https://github.com/kavyachauhan0/learnscope.git
cd learnscope
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements.txt
& ./.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

No API keys or external database are required. On macOS/Linux, use `.venv/bin/python`.

## Tableau setup

Follow [BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md) to build and publish a Tableau workbook,
then add its URL to `bi/tableau.json`. Published Tableau views are snapshots; the
Streamlit charts update directly for each supported upload.
