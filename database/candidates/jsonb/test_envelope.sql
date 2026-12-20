-- Execute after base/0006, base/0007, 0013 and 0015. All fixtures rollback.
begin;
create temporary table envelope_raw_fixture (raw_input text not null, normalized jsonb, retention_class text not null);
do $$
declare
  h text := repeat('a',64); policy jsonb; evals jsonb; modified jsonb; k text; d jsonb := '0'; i integer; b jsonb;
  keys text[] := array['representative_corpus_observed','matrix_leadfinder_semantic_approval',
    'stable_or_intentionally_provider_specific','query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need',
    'safe_cast_or_coercion_exists','durable_lineage_to_raw_json','privacy_pii_classified'];
begin
  if base.jsonb_sha256_v1('{}') <> '44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a'
     or base.jsonb_sha256_v1('{"b":2,"a":1}') <> base.jsonb_sha256_v1('{"a":1,"b":2}')
     or base.jsonb_sha256_v1(null) is not null then raise exception 'hash'; end if;
  if base.envelope_check_v1('{}', 'test', 'v1', base.jsonb_sha256_v1('{"type":"object"}'), 'test', 'v1', base.jsonb_sha256_v1('{"type":"array"}'), '{}') <> 'schema_hash_mismatch' then raise exception 'altered schema'; end if;
  if base.envelope_check_v1('{"id":"x"}', 'test', 'v1', h, 'test', 'v1', h, '{"id":"string"}') <> 'valid'
     or base.envelope_check_v1('{}', 'test', 'v2', h, 'test', 'v1', h, '{}') <> 'unknown_contract_version'
     or base.envelope_check_v1('{}', 'test', null, h, 'test', 'v1', h, '{}') <> 'unknown_contract_version'
     or base.envelope_check_v1('{}', 'test', 'v1', repeat('b',64), 'test', 'v1', h, '{}') <> 'schema_hash_mismatch'
     or base.envelope_check_v1('{}', 'test', 'v1', upper(h), 'test', 'v1', h, '{}') <> 'schema_hash_mismatch'
     or base.envelope_check_v1('{"id":null}', 'test', 'v1', h, 'test', 'v1', h, '{"id":"string"}') <> 'invalid_payload'
     or base.envelope_check_v1(null, 'test', 'v1', h, 'test', 'v1', h, '{}') <> 'invalid_payload' then raise exception 'envelope identity/shape'; end if;
  b := jsonb_build_object('x', repeat('a', 65527));
  if octet_length(b::text) <> 65536 or base.envelope_check_v1(b,'test','v1',h,'test','v1',h,'{}') <> 'valid'
     or base.envelope_check_v1(jsonb_build_object('x',repeat('a',65528)),'test','v1',h,'test','v1',h,'{}') <> 'invalid_payload'
     or base.envelope_check_v1('{"x":"é"}','test','v1',h,'test','v1',h,'{}',10,10) <> 'invalid_payload' then raise exception 'byte boundary'; end if;
  for i in 1..9 loop d := jsonb_build_object('x',d); end loop;
  if base.envelope_check_v1(d,'test','v1',h,'test','v1',h,'{}') <> 'valid'
     or base.envelope_check_v1(jsonb_build_object('x',d),'test','v1',h,'test','v1',h,'{}') <> 'invalid_payload' then raise exception 'depth boundary'; end if;
  select jsonb_build_object('promotion_gates', jsonb_agg(jsonb_build_object('gate_key', key, 'required', true))),
         jsonb_object_agg(key, jsonb_build_object('status','passed','evidence_version','v1'))
    into policy, evals from unnest(keys) key;
  if base.promotion_decision_v1(policy,evals,'v1','pass','v1',true) <> 'eligible' then raise exception 'gates pass'; end if;
  if base.promotion_decision_v1(jsonb_set(policy,'{promotion_gates,0,gate_key}','"unknown"'),evals,'v1','pass','v1',true) <> 'invalid_policy'
     or base.promotion_decision_v1(jsonb_set(policy,'{promotion_gates,0}',policy#>'{promotion_gates,1}'),evals,'v1','pass','v1',true) <> 'invalid_policy'
     or base.promotion_decision_v1(policy,evals - keys[1],'v1','pass','v1',true) <> 'pending_evaluations'
     or base.promotion_decision_v1(policy,evals,'v1','fail','v1',true) <> 'pending_result'
     or base.promotion_decision_v1(policy,evals,'v1','pass','v2',true) <> 'pending_review' then raise exception 'gate negatives'; end if;
  foreach k in array keys loop
    modified := jsonb_set(evals,array[k,'status'],'"not_applicable"');
    if base.promotion_decision_v1(policy,modified,'v1','pass','v1',true) <> 'invalid_required_not_applicable' then raise exception 'required gate %', k; end if;
    modified := jsonb_set(evals,array[k,'evidence_version'],'"v0"');
    if base.promotion_decision_v1(policy,modified,'v1','pass','v1',true) <> 'pending_stale_evidence' then raise exception 'stale gate %', k; end if;
    modified := jsonb_set(evals,array[k,'status'],'"failed"');
    if base.promotion_decision_v1(policy,modified,'v1','pass','v1',true) <> 'pending_failed' then raise exception 'failed gate %', k; end if;
    modified := jsonb_set(evals,array[k,'status'],'"not_evaluated"');
    if base.promotion_decision_v1(policy,modified,'v1','pass','v1',true) <> 'pending_not_evaluated' then raise exception 'unevaluated gate %', k; end if;
    modified := jsonb_set(evals,array[k,'status'],'"blocked"');
    if base.promotion_decision_v1(policy,modified,'v1','pass','v1',true) <> 'pending_blocked' then raise exception 'blocked gate %', k; end if;
  end loop;
  insert into envelope_raw_fixture values
    ('(11) 98765-4321',base.normalize_phone_v1('(11) 98765-4321','BR'),'lab_hold'),
    ('(202) 555-0123',base.normalize_phone_v1('(202) 555-0123','US'),'lab_hold'),
    ('612 345 678',base.normalize_phone_v1('612 345 678','ES'),'lab_hold');
  if (select array_agg(normalized->>'e164' order by raw_input) from envelope_raw_fixture) <>
     array['+5511987654321','+12025550123','+34612345678']
     or exists (select 1 from envelope_raw_fixture where normalized->>'version' <> 'v1' or retention_class <> 'lab_hold')
     or not exists (select 1 from envelope_raw_fixture where raw_input = '(11) 98765-4321')
     or base.normalize_phone_v1('2025550123',null) is not null
     or base.normalize_phone_v1('not a phone','BR') is not null
     or base.normalize_phone('2025550123') <> '+12025550123' then raise exception 'phone or raw preservation'; end if;
end $$;
rollback;
