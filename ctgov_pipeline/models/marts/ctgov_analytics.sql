{{ config(
    materialized='table',
    description='Analysis of trial outcomes by sponsor class, focusing on early termination rates'
) }}

with study_outcomes as (
    select
        nct_id,
        sponsor_class,
        overall_status,
        
        -- Categorize trial outcomes
        case 
            when overall_status in ('TERMINATED', 'WITHDRAWN', 'SUSPENDED') then 'early_stopped'
            when overall_status = 'COMPLETED' then 'completed'
            else 'other'
        end as outcome_category,
        
        -- Flag for closed trials (completed or early stopped)
        case 
            when overall_status in ('COMPLETED', 'TERMINATED', 'WITHDRAWN', 'SUSPENDED') then true
            else false
        end as is_closed_trial
        
    from {{ ref('stg_ctgov__studies') }}
    where sponsor_class is not null
),

sponsor_metrics as (
    select
        sponsor_class,
        
        -- Count metrics
        count(*) as total_trials,
        sum(case when is_closed_trial then 1 else 0 end) as total_closed_trials,
        sum(case when outcome_category = 'early_stopped' then 1 else 0 end) as early_stopped_trials,
        sum(case when outcome_category = 'completed' then 1 else 0 end) as completed_trials,
        
        -- Calculate proportions
        case 
            when sum(case when is_closed_trial then 1 else 0 end) > 0 then
                sum(case when outcome_category = 'early_stopped' then 1 else 0 end)::float / 
                sum(case when is_closed_trial then 1 else 0 end)::float
            else 0
        end as early_stop_rate,
        
        current_timestamp as calculated_at
        
    from study_outcomes
    group by sponsor_class
)


select
    sponsor_class,
    total_trials,
    total_closed_trials,
    early_stopped_trials,
    completed_trials,
    round(early_stop_rate, 4) as early_stop_rate,
    calculated_at
from sponsor_metrics
order by total_closed_trials desc
