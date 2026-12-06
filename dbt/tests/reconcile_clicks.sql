select 'click totals do not reconcile' as failure
where (select coalesce(sum(clicks), 0) from {{ ref('stg_activity') }})
   <> (select coalesce(sum(clicks), 0) from {{ ref('weekly_engagement') }})
or (select coalesce(sum(clicks), 0) from {{ ref('stg_activity') }})
   <> (select coalesce(sum(clicks), 0) from {{ ref('resource_usage') }})
or (select coalesce(sum(clicks), 0) from {{ ref('stg_activity') }})
   <> (select coalesce(sum(clicks), 0) from {{ ref('learner_summary') }})
