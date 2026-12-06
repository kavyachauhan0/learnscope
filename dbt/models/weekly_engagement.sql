-- Grain: one complete course week. Inactive weeks remain in the calendar.
with learner_week as (
    select distinct id_student, course_week from {{ ref('stg_activity') }}
), totals as (
    select course_week, sum(clicks)::bigint as clicks
    from {{ ref('stg_activity') }} group by course_week
), engagement as (
    select
        w.course_week,
        count(distinct current_week.id_student)::integer as active_learners,
        case when w.course_week < s.complete_weeks - 1
             then count(distinct next_week.id_student)::integer end as returned_next_week,
        (select count(*) from {{ source('raw', 'students') }})::integer as enrolled_learners
    from {{ source('raw', 'weeks') }} w
    cross join {{ source('raw', 'settings') }} s
    left join learner_week current_week on w.course_week = current_week.course_week
    left join learner_week next_week
        on current_week.id_student = next_week.id_student
        and next_week.course_week = current_week.course_week + 1
    group by w.course_week, s.complete_weeks
)
select
    e.*,
    coalesce(t.clicks, 0)::bigint as clicks,
    active_learners * 1.0 / nullif(enrolled_learners, 0) as participation_rate,
    returned_next_week * 1.0 / nullif(active_learners, 0) as next_week_return_rate,
    active_learners - lag(active_learners) over (order by e.course_week) as active_change
from engagement e left join totals t using (course_week)
order by course_week
