with active as (
    select distinct user_id, week_index from events
), users as (
    select user_id, min(week_index) as first_week from active group by user_id
)
select c.week_index,
       count(p.user_id) as previously_active, count(n.user_id) as currently_active,
       count(*) filter (where p.user_id is not null and n.user_id is not null) as stayed,
       count(*) filter (where p.user_id is not null and n.user_id is null) as paused,
       count(*) filter (where p.user_id is null and n.user_id is not null
                       and u.first_week = c.week_index) as first_active,
       count(*) filter (where p.user_id is null and n.user_id is not null
                       and u.first_week < c.week_index) as resumed
from calendar c cross join users u
left join active p on p.user_id = u.user_id and p.week_index = c.week_index - 1
left join active n on n.user_id = u.user_id and n.week_index = c.week_index
where c.week_index > 0 group by c.week_index order by c.week_index
