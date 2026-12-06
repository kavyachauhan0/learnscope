-- Grain: one learner, day and resource. Day zero is the course start.
-- Only positive activity during COMPLETE teaching weeks contributes to metrics.
select
    a.id_student,
    a.id_site,
    a.date as course_day,
    cast(floor(a.date / 7.0) as integer) as course_week,
    r.activity_type,
    sum(a.sum_click)::bigint as clicks
from {{ source('raw', 'activity') }} a
join {{ source('raw', 'resources') }} r on a.id_site = r.id_site
cross join {{ source('raw', 'settings') }} s
where a.date >= 0 and a.date < s.complete_weeks * 7 and a.sum_click > 0
group by a.id_student, a.id_site, a.date, r.activity_type
