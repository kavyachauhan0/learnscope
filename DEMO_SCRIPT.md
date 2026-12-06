# LearnScope in two minutes

## 0:00–0:20: Explain the question

“This project asks who returns to an online course and what changes when participation falls. I used real historical data from one Open University offering: 2,292 enrolled learners and 438,424 daily resource-activity records.”

Point at the README architecture: raw CSVs → Python/Pandera validation → DuckDB → dbt models and tests → verified reports → dashboard. The deployed dashboard uses the small reports, so it has no external database connection or API dependency.

## 0:20–0:50: Show retention

On Participation & retention, scroll to **Who is active N weeks after their first week?** At N=0 the denominator is all 1,880 learners with recorded activity. At N=1, 1,419 are active: 75.5%.

“For each offset, I include only cohorts with enough observed follow-up. I sum active learners and eligible learner counts; I do not average cohort percentages or mark unobserved future weeks as zero.”

Hover for denominators. Explain that returning after a gap is allowed, so the line is not required to decline monotonically. This is period activity retention, not continuous survival. The adjacent heatmap separates first-active-week cohorts. The existing next-week-return metric answers a different question about learners currently active in a calendar week.

## 0:50–1:20: Investigate a change

Open **Investigate a week**, initially comparing weeks 34 and 35. Active learners fall from 1,026 to 421. The change reconciles as 0 first-active + 30 resumed − 635 paused = −605.

“Paused means no positive clicks in that particular week, not permanent dropout. The resource chart separately shows which recorded activity changed. The data does not tell me why without checking course schedules or assessment timing.”

## 1:20–1:45: Show engineering evidence

Open a SQL model in the dashboard, then the README's actual dbt lineage graph. Explain a `relationships` test preventing missing references, a composite `unique` test guarding table grain, and a reconciliation test checking totals across reports.

Point to the actual GitHub Actions run once it has executed. Locally, the fixture tests check exact answers on tiny examples, while dbt checks the built warehouse. Do not describe the badge as passing until GitHub shows that result.

## 1:45–2:00: State the limits

“Clicks measure recorded interactions rather than study time. This is one historical course with anonymised codes. Retention describes activity; it does not prove a learning effect. I chose a small, reproducible full build that I could inspect and explain.”

## Be able to explain these five things

1. Why the model grain matters before joins.
2. Why calendar-week return and first-active-week retention differ.
3. Why future missing follow-up is not zero retention.
4. Why CI and dbt tests check different parts of the project.
5. Why the live app needs bundled reports, not the raw database.
