\set ON_ERROR_STOP on
\echo 'DOM-C: actual JSONB and envelope candidates'
\ir ../../ddl/base/0006_jsonb_contract_helpers.sql
\ir ../../ddl/base/0007_search_normalization.sql
\ir ../../candidates/jsonb/0013_jsonb.sql
\ir ../../candidates/jsonb/0015_envelope.sql
\ir ../../candidates/jsonb/test.sql
\ir ../../candidates/jsonb/test_envelope.sql
\echo 'PASS DOM-C JSONB envelope, gate decisions and BR/US/ES samples'
\echo 'DOM-D: actual projection seeds and audit'
\ir ../../ddl/base/0003_base_schemas_roles_context.sql
\ir ../../ddl/base/0008_audit_log.sql
create schema prop4you_leadfinder_group;
\ir ../../ddl/projects/prop4you/leadfinder_group/0005_canonical_jsonschema_registry.sql
\ir ../../ddl/projects/prop4you/leadfinder_group/0006_projection_candidate_review_board.sql
create temporary table replay_counts as select
 (select count(*) from prop4you_leadfinder_group.projection_candidate_groups) g,
 (select count(*) from prop4you_leadfinder_group.projection_candidates) c,
 (select count(*) from prop4you_leadfinder_group.projection_candidate_gate_evaluations) e,
 (select count(*) from prop4you_leadfinder_group.projection_candidate_reviews) r;
\ir ../../ddl/projects/prop4you/leadfinder_group/0005_canonical_jsonschema_registry.sql
\ir ../../ddl/projects/prop4you/leadfinder_group/0006_projection_candidate_review_board.sql
do $$ declare c uuid; k text; s record; begin
 if exists (select 1 from replay_counts rc where rc.g is distinct from (select count(*) from prop4you_leadfinder_group.projection_candidate_groups) or rc.c is distinct from (select count(*) from prop4you_leadfinder_group.projection_candidates) or rc.e is distinct from (select count(*) from prop4you_leadfinder_group.projection_candidate_gate_evaluations) or rc.r is distinct from (select count(*) from prop4you_leadfinder_group.projection_candidate_reviews)) then raise exception 'seed replay counts'; end if;
 select id,candidate_key into strict c,k from prop4you_leadfinder_group.projection_candidates order by candidate_key limit 1;
 begin update prop4you_leadfinder_group.projection_candidate_gate_evaluations set gate_status='not_applicable', evaluation_result='not_applicable' where candidate_id=c and gate_number=1; raise exception 'required not_applicable accepted'; exception when check_violation then null; end;
 update prop4you_leadfinder_group.projection_candidate_gate_evaluations set gate_status='passed',evaluation_result='pass' where candidate_id=c;
 select * into strict s from prop4you_leadfinder_group.v_projection_candidate_gate_status where candidate_key=k;
 if s.required_gate_count is distinct from 7 or s.all_required_gates_passed is distinct from true then raise exception 'seven gates'; end if;
 delete from prop4you_leadfinder_group.projection_candidate_gate_evaluations where candidate_id=c and gate_number=7;
 select * into strict s from prop4you_leadfinder_group.v_projection_candidate_gate_status where candidate_key=k;
 if s.required_gate_count is distinct from 6 or s.all_required_gates_passed is distinct from true then raise exception 'historical six-gate observation changed'; end if;
 update prop4you_leadfinder_group.projection_candidate_reviews set review_status='approved', review_decision='narrow_table_candidate', all_required_gates_passed=true where candidate_id=c;
 if not exists (select 1 from prop4you_leadfinder_group.v_approved_projection_candidates where candidate_key=k) then raise exception 'historical approval observation changed'; end if;
end $$;
\ir ../../candidates/projections/0008_seven_gate_status.sql
\ir ../../candidates/projections/0008_seven_gate_status.sql
do $$ declare c uuid; k text; begin
 select id,candidate_key into strict c,k from prop4you_leadfinder_group.projection_candidates order by candidate_key limit 1;
 if exists (select 1 from prop4you_leadfinder_group.v_approved_projection_candidates where candidate_key=k) then raise exception 'six approved'; end if;
 insert into prop4you_leadfinder_group.projection_candidate_gate_evaluations(candidate_id,gate_key,gate_number,gate_status,evaluation_result) values(c,'privacy_pii_classified',7,'passed','pass');
 if not exists (select 1 from prop4you_leadfinder_group.v_approved_projection_candidates where candidate_key=k) then raise exception 'seven denied'; end if;
 update prop4you_leadfinder_group.projection_candidate_gate_evaluations set gate_key='unknown_gate' where candidate_id=c and gate_number=7;
 if exists (select 1 from prop4you_leadfinder_group.v_approved_projection_candidates where candidate_key=k) then raise exception 'unknown approved'; end if;
 update prop4you_leadfinder_group.projection_candidate_gate_evaluations set gate_key='privacy_pii_classified',gate_status='blocked',evaluation_result='blocked' where candidate_id=c and gate_number=7;
 if exists (select 1 from prop4you_leadfinder_group.v_approved_projection_candidates where candidate_key=k) then raise exception 'blocked approved'; end if;
end $$;
begin;
select base.set_local_context('actor-lab','tenant-lab','request-lab','service');
select audit.record_log('update',p_object_id=>'synthetic-ref',p_changes=>'{"field":"synthetic-private-value"}'::jsonb);
do $$ begin if not exists (select 1 from audit.log where object_id='synthetic-ref' and actor_id='actor-lab' and tenant_id='tenant-lab' and request_id='request-lab' and changes->>'field'='synthetic-private-value') then raise exception 'audit context'; end if; end $$;
rollback;
do $$ begin if exists(select 1 from audit.log where object_id='synthetic-ref') then raise exception 'audit rollback'; end if; end $$;
set enable_seqscan=off;
explain (costs off) select * from prop4you_leadfinder_group.projection_candidate_gate_evaluations where candidate_id=(select id from prop4you_leadfinder_group.projection_candidates order by candidate_key limit 1) order by gate_number;
do $$ declare plan json; begin
 execute 'explain (format json, costs off) select * from prop4you_leadfinder_group.projection_candidate_gate_evaluations where candidate_id=(select id from prop4you_leadfinder_group.projection_candidates order by candidate_key limit 1) order by gate_number' into strict plan;
 if (plan::text like '%projection_candidate_gate_evaluations_candidate_idx%') is distinct from true then raise exception 'gate index not present in forced plan'; end if;
end $$;
reset enable_seqscan;
\echo 'PASS DOM-D seed replay, seven-gate investigation and audit rollback'
\echo 'OBSERVED audit accepts synthetic private value; minimization and retention are not enforced by this proof'
-- Run the real spatial suite only when the server supplies PostGIS. CI can require it.
select exists(select 1 from pg_available_extensions where name='postgis') as domain18_has_postgis \gset
\if :domain18_has_postgis
  create extension postgis;
  \ir geo18.sql
\else
  \echo 'UNVERIFIED PostGIS/SystemArea/SRID: extension unavailable'
  \if :{?domain18_require_postgis}
    select :'domain18_require_postgis' <> 'yes' as domain18_can_skip_geo \gset
    \if :domain18_can_skip_geo
    \else
      do $$ begin raise exception 'PostGIS required for domain18 spatial proof'; end $$;
    \endif
  \endif
\endif
