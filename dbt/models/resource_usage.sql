-- Distinct learner counts are per resource type AND week, and are not additive.
select
    course_week,
    activity_type,
    sum(clicks)::bigint as clicks,
    count(distinct id_student)::integer as active_learners
from {{ ref('stg_activity') }}
group by course_week, activity_type
order by course_week, clicks desc
