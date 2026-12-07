# LearnScope

**Understand how users participate, return and stay active over time.**

**[Try the live demo](https://learnscope.streamlit.app)**

Choose a sample dataset or upload an activity CSV to explore participation and retention.
LearnScope uses Python and SQL to turn timestamped events into interactive charts and
downloadable reports for learning platforms, fitness check-ins and gaming activity.

![LearnScope activity dashboard](docs/activity-overview.png)

## What it does

- Offers three synthetic sample datasets: learning activity, fitness check-ins and gaming.
- Accepts your own activity CSV with configurable user ID, timestamp and activity-type columns.
- Shows weekly active users, event counts and the share of active users who return the following week.
- Measures retention by tracking activity N weeks after each user's first observed week.
- Breaks down event types and shows users staying active, pausing, starting or resuming.
- Lets you inspect the SQL behind each report and download aggregate results.
- Includes a separate Tableau tab for BI exports and published sample dashboards once configured.

**Try this:** Select Learning activity, explore the Retention tab, then switch to Fitness
check-ins to compare participation patterns across the samples.

## How it works

1. **Choose data:** Select a sample or upload a CSV, map its columns and confirm the observation dates.
2. **Validate:** Python and pandas check IDs, timestamps, duplicate events and supported limits.
3. **Calculate:** Four SQL reports run in an in-memory DuckDB database to summarise activity,
   returns, retention and changes between weeks.
4. **Explore and export:** Streamlit displays Plotly charts and tables; aggregate reports can
   be downloaded for further analysis or a Tableau workbook.

A user counts once per active week, regardless of event volume. Retention includes only
users with enough observed follow-up time, so incomplete follow-up is not counted as inactivity.
Users can return after a gap, which means the retention curve can rise.

## Tech stack

| Technology | Role |
| --- | --- |
| Python, pandas | CSV preparation, column mapping and validation |
| SQL, DuckDB | Weekly activity, returns, retention and movement calculations |
| Streamlit, Plotly | Interactive dashboard, charts, uploads and downloads |
| Tableau Public | Aggregate exports and optional embedded sample dashboards |
| pytest, GitHub Actions | Automated tests and continuous integration |
| dbt Core, Pandera | Separate OULAD warehouse case study with SQL models and data contracts |

The [original OULAD case study](docs/OULAD_CASE_STUDY.md) retains the real-data pipeline
and its seven dbt models. Custom uploads use the four SQL reports in [`sql/`](sql/).

## Your own data

Upload a UTF-8 CSV containing a consistent user ID and an ISO timestamp, such as
`2026-01-05T09:00:00Z`. An activity-type column is optional; additional columns are ignored.
Files can contain up to **100,000 rows** and must be no larger than **10 MiB**.

Confirm the actual observation period before analysing. The app uses complete seven-day
weeks and reports excluded records. Observed users are people present in the activity log;
they are not a total registered-user count. The results describe activity patterns, not their causes.

## Tableau integration

The Tableau tab exports the current analysis and can embed a published workbook for each
sample. Workbook creation and publishing are manual: follow
[BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md), then add the view URLs to `bi/tableau.json`.

Published Tableau views are snapshots. Streamlit charts update directly for supported
uploads; uploading a CSV does not automatically send it to Tableau or refresh a public workbook.
