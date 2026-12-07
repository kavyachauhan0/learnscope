> Scope: this document describes the original offline OULAD case study. For the current
> upload workflow, see [README.md](README.md), [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and
> [BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md).

# Understand LearnScope before presenting it

## Thirty-second explanation

“I built an analytics pipeline and dashboard for historical online-course activity. I used
pandas to select and validate one real course offering, DuckDB and dbt SQL to create reporting
tables, and an interactive dashboard to explore weekly participation, returning learners and
resource usage. I verified the calculations using hand-calculated examples and reconciliation
checks. The project uses no model training or external API.”

Say Tableau was used only after you have actually authored and checked the Tableau workbook.
Until then, say “Streamlit dashboard with Tableau-ready exports.”

## Four concepts

1. **Active:** at least one positive recorded resource click in a teaching week.
2. **Return:** of those active this week, how many are active next week?
3. **Cohort:** learners grouped by their first observed active week, followed at later offsets.
4. **Grain:** what one row represents. Joining tables of different grains can multiply totals.

## Why these tools?

- Python/pandas: straightforward CSV handling and chunked filtering.
- DuckDB: analytical SQL without a running database server or cloud bill.
- dbt Core: small, documented SQL models, dependencies and automated data tests.
- Plotly/Streamlit: a complete, deployable interactive presentation from Python.
- CSV exports: the same verified reports can feed Tableau or Power BI.
- pytest: exact answers on tiny examples expose metric errors.
- GitHub Actions: reproduce the checks when the code changes.

## Walk through the SQL in this order

1. `stg_activity.sql`: resources join once on unique keys. Keep positive clicks and complete
   teaching weeks only. Aggregate to learner/day/resource.
2. `weekly_engagement.sql`: generate every week, then left join activity so zero-activity weeks
   remain. Self-join distinct learner-weeks to find next-week returns. Use `LAG` for weekly change.
3. `cohort_retention.sql`: find each learner's first active week, calculate cohort sizes, and
   generate only observable offsets. A zero means observed inactivity; blank means not observed.
4. `learner_summary.sql`: left join activity to enrolled students so nonparticipants remain.
5. `resource_usage.sql`: sum clicks and count distinct participants at each type/week grain.
6. `weekly_transitions.sql`: compare all enrolled learners across adjacent weeks, separating
   stayed, paused, first-active, resumed and inactive-both groups. Reconcile each side and the net
   change. See `UPGRADE_GUIDE.md` for the Sankey and statistical/contract demonstrations.

## A hand-calculable example

This example is synthetic and is used only in tests:

| Week | Active learners | Active next week too | Return |
|---|---|---|---|
| 1 | A, B | A, B | 2/2 |
| 2 | A, B, C | B, C | 2/3 |
| 3 | B, C | None | 0/2 |
| 4 | A, D | Unobserved | Not available |

Full-period headline return is **(2 + 2 + 0) / (2 + 3 + 2) = 4/7**, not the average of
100%, 66.7% and 0%. If only weeks 2–3 are selected, the return is 2/3: the transition from
week 3 to week 4 lies outside the selection. An enrolled fifth learner with no clicks still
counts in the participation denominator.

## Questions you should answer comfortably

- **Why not load all 10M+ source rows into pandas?** Chunking allows filtering the selected
  offering before concatenating, reducing peak memory.
- **How do you know a join is correct?** Unique dimension keys and reference checks run first;
  click totals must reconcile across staging, weekly, learner and resource reports.
- **Why not infer retention from click counts alone?** We need distinct learners in adjacent
  weeks; a prolific learner cannot count as many retained people.
- **Why exclude the partial last week?** Its observation period is shorter, so comparing it
  directly with full weeks can create a misleading decline.
- **What happens when a week has no activity?** It remains in the calendar with zero activity;
  its return percentage is undefined because the denominator is zero.
- **Are these currently enrolled students?** No, these are historical records. Enrolled is a
  fixed baseline; a separate registration table would be needed for a changing enrolment metric.
- **Does more clicking improve grades?** This project cannot establish that. The comparison is
  retrospective and factors such as withdrawal affect activity and outcomes.
- **Is the build incremental?** No. It reproducibly rebuilds a small selected offering. Running
  again does not append or duplicate records. This is appropriate for the fixed historical data.

## Honest resume description

Built a learning-engagement analytics pipeline using Python, pandas, SQL, DuckDB and dbt Core,
with cohort retention, learner-movement analysis, SciPy association statistics, Pandera data
contracts, an interactive Streamlit dashboard, and automated metric verification on real
Open University data.

After publishing Tableau, add that tool and a link. Use `demo/metadata.json` for the actual
selected row counts. Do not claim improved student outcomes or production-scale deployment.

## Weekly retention addition

`weekly_retention.sql` groups the cohort table by weeks after first activity. It divides summed active learners by summed eligible cohort sizes. At offset 1, 1,419 / 1,880 = 75.5%. This differs from the 73.3% next-week return among calendar-week active observations. Future unobserved offsets are excluded and reactivation is allowed. See `DEMO_SCRIPT.md` for a short walkthrough.
