# LearnScope

**Who returns to an online course, and what changes when participation falls?**

LearnScope turns real Open University activity records into validated SQL reports and an interactive dashboard. Explore weekly participation, returning learners, resource usage, and retention after first activity. It runs on a CPU with no API keys or hosted database.

<!-- release-links:start -->
[![LearnScope CI](https://github.com/kavyachauhan0/learnscope/actions/workflows/ci.yml/badge.svg)](https://github.com/kavyachauhan0/learnscope/actions/workflows/ci.yml)

**Live dashboard:** [https://learnscope.streamlit.app](https://learnscope.streamlit.app)
<!-- release-links:end -->

The CI badge becomes meaningful after the repository is published and its first workflow runs. It is not a claim that GitHub CI has already executed. Set the real links using `scripts/configure_release.py`.

## Key findings

For **BBB / 2014J**, covering **2,292 enrolled learners**, **438,424 source activity rows**, and **37 complete teaching weeks**:

- **66.9% participation at the peak:** 1,534 learners were active in teaching week 3.
- **75.5% active one week after first activity:** 1,419 of 1,880 eligible learners, across 15 first-active-week cohorts. This differs from next-week return among currently active learners.
- **51.8% of recorded clicks were on course content:** 820,650 clicks on `oucontent` resources. Click volume does not establish learning effectiveness.

These are descriptive findings about historical records. The full-course weighted next-week return is **73.3%**, a separate metric. [Computed findings](demo/FINDINGS.md) and [provenance](demo/metadata.json) make the numbers inspectable.

## Architecture

```mermaid
flowchart LR
    A[Raw OULAD CSVs] --> B[Python / pandas validation]
    B --> C[Pandera contracts]
    C --> D[Local DuckDB]
    D --> E[dbt SQL models + tests]
    E --> F[Verified aggregate reports]
    F --> G[Streamlit + Plotly dashboard]
    F --> H[Tableau / Power BI exports]
```

The deployed app reads only the small bundled reports. The raw download, warehouse build, and dbt run are local development steps, not work repeated on every visit.
`.gitattributes` preserves the exact bytes of the checksummed demo files across Windows and Linux checkouts.

## Screenshots

Participation, weekly retention and first-active-week cohorts:

![LearnScope participation and retention](docs/participation.png)

Investigating a weekly change:

![Learner movements and resource changes](docs/investigation.png)

Actual dbt lineage generated from this project's manifest and catalog:

![dbt lineage graph](docs/dbt-lineage.png)

## Run in a few steps

Use **Python 3.13**. From PowerShell:

```powershell
git clone https://github.com/kavyachauhan0/LearnScope.git learnscope
Set-Location learnscope
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
& ./.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

If you already have this folder, start at `python -m venv .venv`. On macOS/Linux use `.venv/bin/python` in place of the PowerShell interpreter invocation. Dashboard-only installations can use `requirements.txt`.

The demo uses real anonymised data and works without downloading the full source archive. No secrets, cloud database, billing account, trained model or LLM are needed.

## Retention: what the chart means

At offset **N** after a learner's first observed active week:

**Retention = active learners at N / learners in cohorts with N observed follow-up weeks.**

The [weekly_retention model](dbt/models/weekly_retention.sql) weights by eligible learner counts. It does not average cohort percentages. Future unobserved offsets are excluded rather than counted as zero. Learners can resume after a gap, so this period-retention curve can rise. Hover over the line to inspect its changing denominator.

The view uses the full course, independently of the overview's calendar-week filter. It complements the cohort heatmap and the separate next-week-return metric.

## Build, test and inspect dbt docs

```powershell
& ./.venv/Scripts/python.exe -m learnscope.release_check
& ./.venv/Scripts/python.exe -m pytest -q
& ./.venv/Scripts/python.exe -m ruff check .
& ./.venv/Scripts/python.exe -m learnscope.pipeline --bundle-demo
& ./.venv/Scripts/python.exe -m learnscope.dbt_docs
& ./.venv/Scripts/python.exe -m http.server 8766 --bind 127.0.0.1 --directory output/dbt-docs
```

Open **http://127.0.0.1:8766/** and use the blue lineage-graph control. Generated documentation, its catalog and the local database are in ignored `output/`. The docs screenshot above is from that actual site.

The real-data build passes **38 dbt data tests** across **7 models**. Tests include `unique`, `not_null`, `relationships`, composite-grain uniqueness, accepted outcomes, and metric reconciliation. The fixture suite passes **40 tests**, including exact retention counts, incomplete follow-up, report integrity, and app filtering. [Verification record](VERIFICATION.md)

[GitHub Actions](.github/workflows/ci.yml) runs lint, the deployment preflight and tests on each push/PR. Tests use small synthetic fixtures; the dashboard uses real data. CI needs no credentials or raw-data download. Its actual remote result appears in the badge after publishing.

## Tools

| Tool | Purpose |
|---|---|
| Python, pandas | Chunked source selection and preparation |
| SQL, DuckDB, dbt Core | Local analytics warehouse, documented transformations and data tests |
| Pandera | Executable input contracts and failure reports |
| Streamlit, Plotly | Interactive dashboard and charts |
| SciPy | Descriptive association statistics and model-based intervals |
| pytest, GitHub Actions | Repeatable metric, integrity and application checks |

Tableau/Power BI receive the verified CSVs. A native BI workbook has not been authored automatically; [TABLEAU_GUIDE.md](TABLEAU_GUIDE.md) explains that optional step.

## Deploy and explain

- [MANUAL_STEPS.md](MANUAL_STEPS.md): exact GitHub sign-in, publishing, CI badge and Streamlit steps.
- [DEMO_SCRIPT.md](DEMO_SCRIPT.md): a two-minute project walkthrough and key explanations.
- [INTERVIEW_NOTES.md](INTERVIEW_NOTES.md): SQL choices and metric definitions.
- [GUARDRAILS.md](GUARDRAILS.md): input limits, consistency checks, small samples and recovery.

## Data and scope

OULAD by Jakub Kuzilek, Martin Hlosta and Zdenek Zdrahal, The Open University. This project selects and aggregates one offering under **CC BY 4.0**. [Official UCI dataset](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset) · [Dataset paper](https://doi.org/10.1038/sdata.2017.171)

An active learner has at least one positive resource click in a complete seven-day teaching week. Pre-course days and the incomplete final week are excluded. Enrolment is a fixed baseline including later withdrawals. Clicks are not study time; outcome comparisons are retrospective associations, not causal effects or individual predictions. Very small cohorts are hidden by default, with full aggregates retained in exports.

The project uses reproducible full builds of a small historical offering. It does not implement incremental processing, scheduled jobs, survival analysis, ML training or LLMs. It is independent of and not endorsed by the dataset providers.
