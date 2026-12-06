-- Cohort = first observed active teaching week, NOT registration or first-ever study.
with learner_week as (
    select distinct id_student, course_week from {{ ref('stg_activity') }}
), first_activity as (
    select id_student, min(course_week) as cohort_week from learner_week group by id_student
), sizes as (
    select cohort_week, count(*) as cohort_size from first_activity group by cohort_week
), retained as (
    select f.cohort_week, a.course_week, count(*) as retained_learners
    from first_activity f join learner_week a using (id_student)
    group by f.cohort_week, a.course_week
)
select
    s.cohort_week,
    w.course_week - s.cohort_week as weeks_since_first_activity,
    s.cohort_size::integer as cohort_size,
    coalesce(r.retained_learners, 0)::integer as retained_learners,
    coalesce(r.retained_learners, 0) * 1.0 / s.cohort_size as retention_rate
from sizes s cross join {{ source('raw', 'weeks') }} w
left join retained r on r.cohort_week = s.cohort_week and r.course_week = w.course_week
where w.course_week >= s.cohort_week
order by s.cohort_week, weeks_since_first_activity
