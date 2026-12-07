# LearnScope

**Turn timestamped user activity into participation, return and retention insights.**

[Live application](https://learnscope.streamlit.app) · [![LearnScope CI](https://github.com/kavyachauhan0/learnscope/actions/workflows/ci.yml/badge.svg)](https://github.com/kavyachauhan0/learnscope/actions/workflows/ci.yml)

Choose one of three sample datasets or upload your own activity CSV. Map the user ID,
timestamp and optional activity-type columns, select the observation period, and inspect
the analysis and its SQL. Download the aggregate results for Tableau.

## What you can do

- Try **learning activity**, **fitness check-ins** or **game activity**. These three examples
  are clearly labelled synthetic data, with independently generated expected answers.
- Upload a UTF-8 CSV: **10 MiB / 100,000 rows**, with consistent user IDs and ISO timestamps.
- Analyse weekly active users, next-week returns, retention after first activity,
  event types, and users staying, pausing, starting or resuming.
- Inspect the actual SQL and export aggregate reports without raw rows or user IDs.
- Use a separate **Tableau** tab to export the current analysis and view a matching
  published sample workbook after completing the manual Tableau setup.

This is an **activity-data analyser**, not an arbitrary-CSV analyser. No roster is assumed:
observed users are not total enrolled users. Without outcome labels, the app does not invent
grades, churn predictions or learning effects.

## Basic workflow

```mermaid
flowchart LR
    A[Sample or uploaded CSV] --> B[Map columns and observation dates]
    B --> C[Python / pandas validation]
    C --> D[DuckDB: four readable SQL reports]
    D --> E[Streamlit / Plotly analysis]
    D --> F[Aggregate export for Tableau]
```

SQL runs against an in-memory DuckDB database for the chosen dataset. Table names and queries
are fixed; uploaded values are not executed as SQL or Python. Raw uploads are not written to
disk, globally cached, committed to GitHub or automatically sent to Tableau.

![Activity analysis](docs/activity-overview.png)

## Tech stack

| Tool | Actual use |
|---|---|
| Python, pandas | CSV parsing, column mapping, timestamps and validation |
| DuckDB, SQL | Active users, returns, retention and movement calculations |
| Streamlit, Plotly | Interactive app, charts, file uploads and downloads |
| Tableau Public | Optional published BI view, plus current-analysis exports |
| pytest, GitHub Actions | Metric, upload, integrity and application checks |
| dbt Core, Pandera, SciPy | Retained offline OULAD case study and its tested warehouse |

The custom-upload workflow uses the SQL files in [`sql/`](sql/); it does **not** pretend
to run uploaded data through the separate OULAD dbt project.

## Run locally

Use Python **3.13**:

```powershell
git clone https://github.com/kavyachauhan0/learnscope.git
Set-Location learnscope
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
& ./.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

Dashboard-only installations can use `requirements.txt`. On macOS/Linux, use
`.venv/bin/python` instead. No API key, trained model, external database or paid service
is needed for local analysis.

## Try the samples

| Sample | Events | Observed users | Complete weeks |
|---|---:|---:|---:|
| Learning activity | 164 | 24 | 6 |
| Fitness check-ins | 246 | 36 | 6 |
| Game activity | 192 | 30 | 8 |

The app preselects the samples' correct mappings and observation dates. For uploads, you
must confirm those settings: the last recorded event alone does not establish when data
collection ended. Extra columns are ignored.

See [`samples/expected_metrics.json`](samples/expected_metrics.json) to check your own
calculations. Multiple events in a week count as only one active user. The final week has
no observed next-week return; retention excludes cohorts without enough follow-up.
Reactivation is allowed, so a retention curve can rise.

## Tableau: implemented integration versus manual work

The tab, dataset-specific URL configuration, safe embedding, open-dashboard button and
current-analysis export are coded. **The Tableau workbooks still require manual authoring
and publication.** Empty URLs display a setup message rather than a fake dashboard.

A published Tableau view is a separate snapshot. Selecting another sample loads its own
configured link. Private uploaded data never silently replaces a public Tableau workbook:
download its aggregate pack and refresh a workbook yourself if desired.

Follow **[BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md)**, then put the sample view URLs in
[`bi/tableau.json`](bi/tableau.json) and push that configuration.

## Verification and deployment

```powershell
& ./.venv/Scripts/python.exe -m learnscope.release_check
& ./.venv/Scripts/python.exe -m pytest -q
& ./.venv/Scripts/python.exe -m ruff check .
```

Deploy `streamlit_app.py` from `main` on Streamlit Community Cloud, with Python 3.13 and no
secrets. Keep `samples/`, `sql/`, `bi/`, `learnscope/` and the existing `demo/` bundle in Git.
Do not upload `.venv/`, `.cache/`, `output/` or credentials.

Invalid IDs/dates, exact duplicate events and unsupported file sizes are rejected.
Partial final weeks and out-of-period records are excluded with counts shown. Uploaded
activity labels are protected against spreadsheet formula execution in exports. Counts
are descriptive; the app does not determine why participation changed.

## SQL and dbt evidence

The original warehouse has seven models and 38 dbt data tests, including `unique`,
`not_null`, `relationships` and metric reconciliation. The Python suite includes both
the retained warehouse checks and the new activity-upload checks.

![Generated dbt lineage](docs/dbt-lineage.png)

## Original real-data case study

The repository also retains the original **OULAD** pipeline: 2,292 enrolled learners,
438,424 source records, seven documented dbt models, data contracts and reconciliation tests.
Its source preparation, SQL models, generated docs and lineage screenshot remain available
for studying data engineering: [OULAD case study](docs/OULAD_CASE_STUDY.md),
[lineage](docs/dbt-lineage.png), [source models](dbt/models/).

OULAD attribution: Kuzilek, Hlosta and Zdrahal, The Open University, **CC BY 4.0**.
[Official dataset](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset).
The three new samples are synthetic; do not describe their findings as real-world impact.
