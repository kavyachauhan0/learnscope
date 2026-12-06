select 'weekly learner movements do not reconcile' as failure
from {{ ref('weekly_transitions') }} t
join {{ ref('weekly_engagement') }} current on current.course_week = t.course_week
join {{ ref('weekly_engagement') }} previous on previous.course_week = t.course_week - 1
where t.stayed_active + t.paused <> t.previously_active
   or t.stayed_active + t.first_active + t.resumed <> t.currently_active
   or t.stayed_active + t.paused + t.first_active + t.resumed + t.inactive_both
      <> t.enrolled_learners
   or t.currently_active <> current.active_learners
   or t.previously_active <> previous.active_learners
   or t.previous_clicks <> previous.clicks
   or t.current_clicks <> current.clicks
