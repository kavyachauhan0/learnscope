# Original OULAD warehouse case study

This is the retained offline data-engineering case study. The current deployed UI is the
sample/upload activity analyser described in [the main README](../README.md). Older
screenshots below show the previous OULAD interface, not the current upload interface.

## Data and findings

Offering BBB / 2014J has 2,292 enrolled learners, 438,424 source activity rows and 37 complete
teaching weeks. 1,880 learners have positive included activity; 1,582,971 included clicks
reconcile across report grains.

- Peak participation: 1,534 learners in teaching week 3 (66.9% of enrolment).
- Active one week after first activity: 1,419 / 1,880 eligible learners (75.5%).
- Course-content resources account for 820,650 clicks (51.8%).

These describe historical records. They do not measure learning effectiveness or causation.
Inspect [computed findings](../demo/FINDINGS.md) and [provenance](../demo/metadata.json).

## Pipeline

Raw OULAD CSVs -> pandas selection -> Pandera contracts -> DuckDB -> dbt SQL and tests ->
verified aggregate reports. Seven models have 38 data tests including unique, not_null,
relationships, grain uniqueness and reconciliation. Checksums protect the bundled exports.

From the project root, after installing requirements-dev.txt:

```powershell
& ./.venv/Scripts/python.exe -m learnscope.pipeline --bundle-demo
& ./.venv/Scripts/python.exe -m learnscope.dbt_docs
& ./.venv/Scripts/python.exe -m http.server 8766 --bind 127.0.0.1 --directory output/dbt-docs
```

The first command downloads the source archive if missing and rebuilds the warehouse.
For offline use, download the OULAD archive from the official source and pass its path
with `--archive path/to/anonymisedData.zip`. Raw files and the local warehouse stay ignored.

![Generated dbt lineage](dbt-lineage.png)

![Previous OULAD participation interface](participation.png)

## Definitions and source

An active learner has at least one positive resource click in a complete seven-day teaching
week. Pre-course records and the incomplete final week are excluded. Enrolment is a fixed
baseline including later withdrawals. Clicks are not study time. Outcomes are retrospective
associations, not predictions. Reactivation is allowed in period retention.

OULAD: Jakub Kuzilek, Martin Hlosta and Zdenek Zdrahal, The Open University, CC BY 4.0.
[Official dataset](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset).
The new learning/fitness/game sample files are synthetic and separate from OULAD.
