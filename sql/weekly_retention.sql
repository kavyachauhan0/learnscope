with active as (
    select distinct user_id, week_index from events
), first_week as (
    select user_id, min(week_index) as first_week from active group by user_id
)
select c.week_index as weeks_since_first_activity,
       count(f.user_id) as eligible_users, count(a.user_id) as active_users,
       count(a.user_id) * 1.0 / nullif(count(f.user_id), 0) as retention_rate
from calendar c
join first_week f on f.first_week + c.week_index <= (select max(week_index) from calendar)
left join active a on a.user_id = f.user_id and a.week_index = f.first_week + c.week_index
group by c.week_index order by c.week_index
