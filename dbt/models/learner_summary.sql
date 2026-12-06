-- Grain: one enrolled learner, including learners without recorded positive activity.
with activity as (
    select
        id_student,
        count(distinct course_week)::integer as active_weeks,
        count(distinct course_day)::integer as active_days,
        sum(clicks)::bigint as clicks
    from {{ ref('stg_activity') }} group by id_student
)
select
    s.id_student,
    s.final_result,
    coalesce(a.active_weeks, 0) as active_weeks,
    coalesce(a.active_days, 0) as active_days,
    coalesce(a.clicks, 0)::bigint as clicks,
    case
        when coalesce(a.active_weeks, 0) = 0 then 'No recorded activity'
        when a.active_weeks <= 4 then '01-04 active weeks'
        when a.active_weeks <= 12 then '05-12 active weeks'
        else '13+ active weeks'
    end as engagement_band
from {{ source('raw', 'students') }} s left join activity a using (id_student)
