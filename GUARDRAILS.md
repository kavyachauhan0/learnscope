> Scope: this document describes the original offline OULAD case study. For the current
> upload workflow, see [README.md](README.md), [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and
> [BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md).

# LearnScope guardrails

These checks protect the source-to-report workflow and the interpretation of its results.
They use the existing stack and require no new service or credentials.

## Source input

- Required fields, key uniqueness, allowed outcomes, nonnegative clicks and reference checks
  run before building the reports. Pandera failures produce a detailed CSV.
- Downloads are capped at **64 MiB**. Each selected ZIP member is capped at **512 MiB**
  uncompressed. Ambiguous duplicate member names are rejected. The archive is never extracted.
- Activity is filtered in chunks and the selected activity table is capped at **2 million rows**.
  Other selected source tables are capped at **10,000 rows** each. The dashboard supports at most
  **10,000 learners** and **104 complete teaching weeks**.
- The existing default offering fits comfortably inside those limits. Large offerings fail
  explicitly instead of consuming unbounded memory.

## Report integrity and consistency

- Each completed build writes `manifest.json` with SHA-256 hashes of the exact report files.
- The dashboard reads bounded file snapshots once, validates those exact bytes, and parses
  those same bytes. Missing, changed, oversized or mismatched files stop rendering with a rebuild
  instruction. Manifest entries cannot name arbitrary paths or extra files.
- It independently verifies report keys, counts, calendars, percentages, cohort bounds,
  participating-learner totals, and reconciliations between weekly/cohort/resource/movement data.
  A metadata “passed” flag alone is insufficient.
- Data validation and report verification happen before promotion. The manifest is published
  last so an incomplete/mixed generation is rejected. A rejected source build leaves the previous
  verified outputs intact. The rebuild tests verify this behavior.

Hashes detect accidental edits and mixed generations; they are **not a digital signature**.
Someone who controls the files and code can also replace the manifest. These checks do not
establish authenticity against a malicious administrator or provide transactional filesystem
publication across multiple processes.

## Downloads and presentation

- The ZIP export uses an explicit allowlist of aggregate reports and provenance. Unrelated CSVs,
  local source files, the DuckDB database and failure logs are not included.
- It exports the exact bytes that passed snapshot validation, rather than rereading a changed
  directory at download time.
- Text inserted into custom HTML is escaped. Dataset and research links use fixed known URLs.
- Small cohorts with **fewer than 10 learners** are hidden by default. They can be displayed
  explicitly, with sample sizes shown. Complete aggregates remain in the BI export. This is a
  presentation safeguard, not a formal anonymisation or privacy guarantee.

## Statistical interpretation

- Nonfinite inputs, negative/fractional counts, missing fields and duplicated outcome aggregates
  are rejected. Week filters must be whole, ordered, in-bounds observed weeks.
- Zero denominators produce unavailable rates, not fabricated zero percentages. Unobserved
  future cohort cells remain blank; incomplete final weeks are excluded.
- Groups below **30 learners** receive a sample-size note. This is a presentation heuristic,
  not a claim that larger groups automatically meet statistical assumptions.
- Sparse expected counts use the reproducible Monte Carlo test. Insufficient outcome variation
  produces no significance test. Effect sizes, interval assumptions and retrospective limitations
  remain visible; no causal claim or grade/dropout prediction is generated.

## Recovering from a blocked report

Do not disable checks to make an invalid bundle load. Rebuild from the selected source:

```powershell
& ./.venv/Scripts/python.exe -m learnscope.pipeline --bundle-demo
```

Keep all files in `demo/`, including `manifest.json`, together when publishing. Raw source failures
are described in `.cache/contract_failures.csv` when a Pandera contract rejects the input.

Implementation: `learnscope/guardrails.py`, `data.py`, `statistics.py` and `pipeline.py`.
Regression checks: `tests/test_guardrails.py` plus the existing metric and app tests.
