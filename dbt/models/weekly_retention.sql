-- Grain: one week offset after first observed activity.
-- Each offset includes only cohorts with that much observed follow-up.
-- Learners may resume activity: this is period retention, not continuous survival.
select
    weeks_since_first_activity,
    sum(retained_learners)::integer as active_learners,
    sum(cohort_size)::integer as eligible_learners,
    count(*)::integer as eligible_cohorts,
    sum(retained_learners) * 1.0 / nullif(sum(cohort_size), 0) as retention_rate
from {{ ref('cohort_retention') }}
group by weeks_since_first_activity
order by weeks_since_first_activity
