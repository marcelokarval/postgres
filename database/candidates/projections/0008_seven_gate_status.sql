-- Candidate migration, deliberately not registered in the installer.
-- Apply after prop4you/leadfinder_group/0006; preserves existing view columns/types.
-- Replacing the view also updates consumers such as v_approved_projection_candidates.
-- This guards publication through that view; it does not validate evidence freshness
-- or prevent direct writes to review records.
create or replace view prop4you_leadfinder_group.v_projection_candidate_gate_status as
select c.candidate_key, c.json_path, g.group_key, g.lane_key, g.sequence_number,
       c.projection_shape, c.review_status,
       count(*) filter (where e.required) as required_gate_count,
       count(*) filter (where e.required and e.gate_status = 'passed') as passed_required_gate_count,
       count(*) filter (where e.required and e.gate_status in ('failed','blocked')) as blocking_required_gate_count,
       (count(e.id) = 7 and coalesce(bool_and(
         e.required and e.policy_key = 'lfg_projection_policy.v1' and e.policy_version = 'v1'
         and e.gate_status = 'passed' and e.evaluation_result = 'pass'
         and (e.gate_number, e.gate_key) in (
           (1, 'representative_corpus_observed'),
           (2, 'matrix_leadfinder_semantic_approval'),
           (3, 'stable_or_intentionally_provider_specific'),
           (4, 'query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need'),
           (5, 'safe_cast_or_coercion_exists'),
           (6, 'durable_lineage_to_raw_json'),
           (7, 'privacy_pii_classified')
         )
       ), false)) as all_required_gates_passed
from prop4you_leadfinder_group.projection_candidates c
join prop4you_leadfinder_group.projection_candidate_groups g on g.id = c.group_id
left join prop4you_leadfinder_group.projection_candidate_gate_evaluations e on e.candidate_id = c.id
where c.active = true and g.active = true
group by c.candidate_key, c.json_path, g.group_key, g.lane_key, g.sequence_number,
         c.projection_shape, c.review_status;
