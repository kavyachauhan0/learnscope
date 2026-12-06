with expected as (
    select weeks_since_first_activity, sum(retained_learners) as active_learners,
           sum(cohort_size) as eligible_learners, count(*) as eligible_cohorts
    from {{ ref('cohort_retention') }} group by weeks_since_first_activity
)
select coalesce(actual.weeks_since_first_activity, expected.weeks_since_first_activity) as invalid_offset
from {{ ref('weekly_retention') }} actual
full outer join expected using (weeks_since_first_activity)
where actual.active_learners is distinct from expected.active_learners
   or actual.eligible_learners is distinct from expected.eligible_learners
   or actual.eligible_cohorts is distinct from expected.eligible_cohorts
   or actual.retention_rate not between 0 and 1
   or abs(actual.retention_rate - expected.active_learners * 1.0
          / nullif(expected.eligible_learners, 0)) > 0.000000001
