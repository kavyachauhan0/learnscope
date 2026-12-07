> Scope: this document describes the original offline OULAD case study. For the current
> upload workflow, see [README.md](README.md), [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and
> [BI_MANUAL_STEPS.md](BI_MANUAL_STEPS.md).

# Tableau worksheet recipe

The app already contains the interactive charts. These instructions reproduce them in Tableau
using prepared CSVs; they are not instructions for a separate data-engineering build.

## Sources

Connect to these CSV files as **separate data sources**. Do not join the reporting tables:
their grains differ and a join can multiply counts.

| Source | Grain |
|---|---|
| `weekly_engagement.csv` | One complete teaching week |
| `cohort_retention.csv` | One first-active-week cohort and week offset |
| `resource_usage.csv` | One teaching week and resource type |
| `outcome_comparison.csv` | One observed engagement band and final outcome |
| `weekly_transitions.csv` | One destination week and its reconciled learner movements |

Use the files in `demo/` for the checked-in demonstration or `output/` after rebuilding.
The source keys are zero-based. Add a display calculation `[Course Week] + 1` and call it
**Teaching week**. Treat week keys as whole-number dimensions when building the heatmap.

## Dashboard 1: Participation & retention

1. **Weekly participation:** from `weekly_engagement`, put Teaching week on Columns,
   `SUM(Active Learners)` on Rows, and use a green Line mark. Add Clicks and Participation Rate
   to the tooltip. Set a teaching-week range filter.
2. **Next-week return:** use the same source. Put Teaching week on Columns and
   `AVG(Next Week Return Rate)` on Rows with Bar marks. Format as percentage.
   The final course week is null because it has no observed follow-up.
3. **Cohort heatmap:** from `cohort_retention`, put `Weeks Since First Activity` on Columns,
   `Cohort Week` on Rows, and `AVG(Retention Rate)` on Color. Use Square marks and a sequential
   green palette from 0 to 1. Put Cohort Size on Detail/Tooltip, never SUM it across offsets.
   Missing future combinations should stay blank, not be replaced with zero.

Useful KPI calculations on the weekly source:

```text
// Enrolled learners: repeated fixed baseline, so use MAX, not SUM.
MAX([Enrolled Learners])

// Average weekly active, not unique active students over the selected period.
AVG([Active Learners])

// Total selected positive clicks.
SUM([Clicks])
```

For the full-course weighted return KPI:

```text
SUM([Returned Next Week]) /
SUM(IF NOT ISNULL([Returned Next Week]) THEN [Active Learners] END)
```

If filtering the return KPI to a week range, create integer parameters **Start Week Key** and
**End Week Key** and include only transitions inside the range:

```text
SUM(IF [Course Week] >= [Start Week Key]
    AND [Course Week] < [End Week Key]
    THEN [Returned Next Week] END)
/
SUM(IF [Course Week] >= [Start Week Key]
    AND [Course Week] < [End Week Key]
    AND NOT ISNULL([Returned Next Week])
    THEN [Active Learners] END)
```

Use the same parameter range for the participation chart (`<= End Week Key`). The return chart
uses `< End Week Key` so it does not imply activity in an unselected follow-up week. One selected
week has no within-selection return rate. Do not average weekly percentages for the headline KPI.

## Dashboard 2: Resources & outcomes

1. **Resource usage:** from `resource_usage`, put Activity Type on Rows and SUM(Clicks) on
   Columns. Sort descending. Sum clicks across selected weeks; do not sum distinct learner
   counts and label that total as unique people.
2. **Outcome composition:** from `outcome_comparison`, put Engagement Band on Columns,
   SUM(Learners) on Rows and Final Result on Color. Use stacked bars and Percent of Total
   calculated within each engagement band. Verify each bar sums to 100%.
3. Keep the outcome chart full-course; it cannot be filtered by week from this aggregate.

Add text explaining that click activity is not study time and the outcome comparison is
descriptive. Do not label this dashboard “dropout prediction.” Course codes are anonymised;
do not invent subject names for BBB.

## Presentation and publishing

- Use a light background, dark green headings and one consistent green accent.
- Label the course **BBB / 2014J** and state the data is historical Open University data.
- Show the precise metric definitions in captions/tooltips.
- Include three findings from `demo/FINDINGS.md`, with their observation periods.
- Preserve the OULAD attribution from `metadata.json` and README.
- Save to your Tableau Public account. Confirm tooltip values against the CSV before sharing.

## Optional investigation worksheet

Use `weekly_transitions.csv` as its own source. Filter Course Week to one destination week.
Place Measure Names on Rows and Measure Values on Columns, keeping Stayed Active, Paused,
First Active and Resumed. A horizontal bar chart is a straightforward alternative to the
coded app's Sankey diagram. Check that:

```text
Previously Active = Stayed Active + Paused
Currently Active = Stayed Active + First Active + Resumed
Currently Active - Previously Active = First Active + Resumed - Paused
```

The destination week key is zero-based. Paused means inactive in that specific week, not
permanent withdrawal. Keep this source separate from the weekly table to avoid fan-out.
