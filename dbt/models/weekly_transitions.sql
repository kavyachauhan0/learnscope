-- Grain: one destination week. Compare each enrolled learner with the preceding week.
-- These are activity transitions, not predictions or permanent-dropout labels.
with learner_week as (
    select id_student, course_week, sum(clicks) as clicks
    from {{ ref('stg_activity') }} group by id_student, course_week
), first_week as (
    select id_student, min(course_week) as first_active_week
    from learner_week group by id_student
)
select
    w.course_week,
    count(*)::integer as enrolled_learners,
    count(*) filter (where previous.id_student is not null)::integer as previously_active,
    count(*) filter (where current.id_student is not null)::integer as currently_active,
    count(*) filter (where previous.id_student is not null and current.id_student is not null)
        ::integer as stayed_active,
    count(*) filter (where previous.id_student is not null and current.id_student is null)
        ::integer as paused,
    count(*) filter (where previous.id_student is null and current.id_student is not null
                    and f.first_active_week = w.course_week)::integer as first_active,
    count(*) filter (where previous.id_student is null and current.id_student is not null
                    and f.first_active_week < w.course_week)::integer as resumed,
    count(*) filter (where previous.id_student is null and current.id_student is null)
        ::integer as inactive_both,
    coalesce(sum(previous.clicks), 0)::bigint as previous_clicks,
    coalesce(sum(current.clicks), 0)::bigint as current_clicks
from {{ source('raw', 'weeks') }} w
cross join {{ source('raw', 'students') }} s
left join learner_week previous
    on s.id_student = previous.id_student and previous.course_week = w.course_week - 1
left join learner_week current
    on s.id_student = current.id_student and current.course_week = w.course_week
left join first_week f on f.id_student = s.id_student
where w.course_week > 0
group by w.course_week order by w.course_week
