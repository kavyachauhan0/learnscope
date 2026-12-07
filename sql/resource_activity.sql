select week_index, activity_type, count(*) as event_count,
       count(distinct user_id) as active_users
from events group by week_index, activity_type order by week_index, activity_type
