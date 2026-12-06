select 'invalid weekly counts or rates' as failure
from {{ ref('weekly_engagement') }}
where active_learners > enrolled_learners
   or returned_next_week > active_learners
   or next_week_return_rate not between 0 and 1
union all
select 'invalid cohort counts or rates'
from {{ ref('cohort_retention') }}
where retained_learners > cohort_size or retention_rate not between 0 and 1
