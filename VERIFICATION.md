# Verification record

Verified on **6 December 2026** in the project's local Python 3.13.5 environment.

## Official data build

Command: `python -m learnscope.pipeline --bundle-demo`

- Offering: **BBB / 2014J**.
- Selected source: **2,292** learner rows, **438,424** activity rows, **207** resource rows,
  and one course-length record.
- Observation period: **37 complete teaching weeks**; pre-course activity and the incomplete
  final week are excluded.
- **1,880** enrolled learners have positive recorded activity in those weeks.
- **1,582,971** included clicks reconcile between staging, weekly, learner and resource models.
- dbt Core **1.12.8**, dbt-duckdb **1.11.1**, DuckDB **2.0.1**.
- dbt: **7 models built, 38 data tests passed**, no warnings, errors or skips.
- A local build took approximately **10.2 seconds through source selection, validation, dbt
  and metric checks**, with the source archive already downloaded. This is one machine's
  observation, not a general performance benchmark or first-download timing.
- Aggregate demo/report bundle: approximately **28 KB** before screenshots, including its manifest.
- Source archive SHA-256:
  `f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4`.

Full provenance and exclusion counts are recorded in `demo/metadata.json`. Repeated source
activity rows are counted and preserved, not silently interpreted as ingestion errors.

## Automated verification

- `python -m pytest -q`: **40 passed**.
- `python -m ruff check .`: **all checks passed**.
- `python -m pip check`: **no broken requirements found**.

The suite verifies exact weekly and cohort values on a small hand-calculated fixture, weighted
return denominators, the absence of future cohort cells, inactive-week preservation, invalid
source rejection, repeatable rebuilds, a real dbt execution, and dashboard rendering/filtering.

The synthetic five-learner fixture exists only in tests. The dashboard uses the real data above.

Guardrail regressions also verify rejection of edited files, invalid but checksum-consistent
rates/movements, unbounded calendars, invalid filters, ambiguous archives, duplicate statistical
aggregates and nonfinite inputs. They verify that unrelated CSVs are excluded from validated
download snapshots and a bad source leaves the previous published reports intact.

## Browser checks

Using a local headless Chromium browser against the running Streamlit app:

- All three tabs rendered with **no JavaScript page errors**.
- Nine charts rendered; desktop screenshots are in `docs/`.
- The reporting bundle downloaded as `learnscope-reports.zip`.
- The ZIP contains six reporting CSVs, metadata, statistics and findings.
- The downloaded weekly CSV sums to **1,582,971 clicks**, matching the verified warehouse.
- A mobile viewport was inspected separately.

## External steps not performed

- Streamlit publishing still requires the user's account; no live app URL is claimed.
- The standalone local Git repository and CI workflow are ready, but public GitHub publishing was blocked by automatic approval review pending explicit authorisation. No remote CI pass is claimed.
- No Tableau account was accessed. The Tableau workbook must still be authored/published using
  `TABLEAU_GUIDE.md`; the coded Streamlit dashboard and Tableau-ready CSV reports are complete.
- The README badge links to the actual LearnScope CI workflow.
- No hosted database or API credentials were configured because the local system needs none.

## Retention and standalone release

A seventh model, `weekly_retention`, weights each observed relative-week offset by eligible cohort learner counts. Its test fixture verifies exact changing denominators and permits reactivation. The actual dbt docs/catalog were generated and the native lineage graph captured as `docs/dbt-lineage.png`. The standalone workflow executes lint, deployment preflight and 40 tests on Ubuntu/Python 3.13. A fresh-clone temporary directory issue was corrected. `.gitattributes` preserves checksummed report bytes across Windows/Linux checkouts.
