> Scope: this document describes the original offline OULAD case study. For the current
> upload workflow, see [README.md](README.md), [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and
> [BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md).

# The focused upgrade: what to learn in two days

LearnScope now has three additions on top of the existing SQL pipeline and dashboard.
Each has an actual implementation, verification and a visible demonstration. No model training
or account-based service was added.

| Role | New skills demonstrated | Tool and implementation |
|---|---|---|
| Data analyst | Investigate a change, decompose a metric, explain learner movements | SQL self-joins, pandas, Plotly Sankey and resource delta charts |
| Data engineer | Enforce contracts, inspect bad inputs, preserve consistent published reports | Pandera, dbt reconciliation tests, CSV failure reports and existing CI |
| Data scientist | Test association, separate effect size from significance, explain uncertainty | SciPy chi-square/Monte Carlo, Cramér's V, Wilson intervals |

Python, SQL, ETL, validated metrics and visualisation appear in the current
[Amazon India DE internship](https://www.amazon.jobs/en/jobs/10496769/data-engineer-intern-2027)
and [BIE internship](https://www.amazon.jobs/en/jobs/10498165/business-intelligence-engineer-intern-2027).
The specific tool choices here keep those skills demonstrable on a laptop with a small project.

## 1. Investigate a week

Open **Investigate a week**. The default is the largest observed weekly participation decline;
you can select another destination week. This choice is an investigation starting point, not
a statistical anomaly detector. The explorer is independent of the overview range filter.

- Stayed active: positive activity in both weeks.
- Paused: positive activity before, none in the destination week.
- First active: first observed teaching-week activity occurs in the destination week.
- Resumed: active before an intervening gap, absent the preceding week, active again now.
- Inactive both: no positive activity in either compared week.

The net active change is **first active + resumed - paused**. The Sankey includes the full
enrolled baseline and reconciles with the weekly counts. Resource deltas separately account
for the click-total change. Resource clicks cannot identify the cause of learner movements.

Read `dbt/models/weekly_transitions.sql`. Be able to explain why it uses one distinct learner/week
before joining, why every enrolled learner is included, and why the first teaching week has
no comparison row. Download one investigation and verify its arithmetic by hand.

## 2. Explain a statistical result

Open **Resources & statistics**. The statistical panel uses the entire course, not the overview
week filter. Pass and Distinction are combined; Fail and Withdrawn are combined. Engagement bands
are based on the full period, so this is retrospective and cannot be used as an early predictor.

- **Chi-square test:** asks whether the observed outcome-group counts differ from an
  independence model. The p-value is not the probability that the null hypothesis is true.
- **Cramér's V:** summarises categorical association strength on a 0–1 scale. It is not prediction
  accuracy, and a tiny p-value does not by itself indicate a practically important difference.
- **95% Wilson interval:** a binomial, model-based interval for a group's pass share. It assumes
  independent Bernoulli observations. The historical counts themselves are observed exactly;
  these intervals do not guarantee results for a different course or future learners.
- **Sparse expected counts:** trigger a fixed-seed, 4,999-resample Monte Carlo version of the
  test instead of silently relying on the large-sample approximation.

This is one exploratory association test, not a causal evaluation. Withdrawal can reduce the
opportunity to accumulate activity, and other variables are not controlled. Do not conclude
that increasing clicks will improve grades. The test and effect size can be verified with the
small, hand-calculated tests in `tests/test_statistics.py`.

Implementation: `learnscope/statistics.py`. Documentation:
[SciPy chi-square](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.chi2_contingency.html).

## 3. Demonstrate a contract failure

Expand **Data contracts · inspect a controlled failure** and run the demonstration. It uses
three labelled synthetic records, not modified source data. Pandera reports the duplicated
student identifiers and invalid outcome together. You can download the report.

The same contract definitions validate the four real selected source tables. Additional
reference checks prevent missing students/resources from corrupting joins. The CLI stores real
schema-failure details in `.cache/contract_failures.csv`; a rejected build does not promote its
data over the previously verified reports. Source records are never silently repaired.

Read `learnscope/contracts.py`. Learn required columns, allowed values, key uniqueness,
row validation, foreign-key checks, and why source checks complement downstream dbt tests.
Reference: [Pandera lazy validation](https://pandera.readthedocs.io/en/stable/lazy_validation.html).

## Suggested learning schedule

### Day 1: understand and verify

1. Run the app and follow the investigation with one week (30–45 minutes).
2. Read the staging, weekly and transition SQL; verify one movement calculation (60–90 minutes).
3. Read the contracts and run the controlled failure; inspect three tests (45–60 minutes).
4. Explain cohorts and weighted return from `INTERVIEW_NOTES.md` (45–60 minutes).

### Day 2: practise and present

1. Work through the hand-calculated chi-square and interval examples (60–90 minutes).
2. Rebuild once, run tests, and inspect the exported results (30–45 minutes).
3. If desired, author the Tableau version using the supplied guide (1–2 hours).
4. Write three defensible observations and record a two-minute demonstration (45–60 minutes).

These are planning estimates, not a requirement to memorise framework internals. Prioritise
explaining the calculations and limitations you actually use.

## Resume description after understanding the implementation

Built a learning-analytics pipeline using Python, SQL, DuckDB and dbt, with weekly learner-movement
analysis, Pandera data contracts, SciPy association statistics, automated reconciliation checks
and an interactive Streamlit dashboard on real Open University data.

Add Tableau to that description only after authoring and checking its workbook.
