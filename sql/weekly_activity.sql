with active as (
    select distinct user_id, week_index from events
), totals as (
    select week_index, count(*) as event_count from events group by week_index
)
select c.week_index, count(distinct a.user_id) as active_users,
       coalesce(max(t.event_count), 0) as event_count,
       case when c.week_index < (select max(week_index) from calendar)
            then count(distinct n.user_id) end as returned_next_week,
       case when c.week_index < (select max(week_index) from calendar)
            then count(distinct n.user_id) * 1.0 / nullif(count(distinct a.user_id), 0)
            end as next_week_return_rate
from calendar c
left join active a on a.week_index = c.week_index
left join active n on n.user_id = a.user_id and n.week_index = a.week_index + 1
left join totals t on t.week_index = c.week_index
group by c.week_index order by c.week_index
