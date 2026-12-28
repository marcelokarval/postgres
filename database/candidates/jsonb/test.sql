begin;
do $$
declare policy jsonb; depth10 jsonb := '0'; depth11 jsonb; deep jsonb := '0'; i integer; b jsonb; wide jsonb;
begin
  if not base.jsonb_contract_v1('{"id":"x"}', '{"id":"string"}') then raise exception 'valid structure'; end if;
  if base.jsonb_contract_v1('{"id":1}', '{"id":"string"}') or base.jsonb_contract_v1('{}', '{"id":"string"}')
     or base.jsonb_contract_v1('{}', '{"id":"unknown"}') or base.jsonb_contract_v1('[]', '{}') then raise exception 'invalid structure'; end if;
  b := jsonb_build_object('x', repeat('a', 65527)); -- JSONB serialization adds 9 bytes
  if octet_length(b::text) <> 65536 or not base.jsonb_contract_v1(b, '{}') then raise exception 'byte boundary'; end if;
  if base.jsonb_contract_v1(jsonb_build_object('x', repeat('a', 65528)), '{}') then raise exception 'byte overflow'; end if;
  for i in 1..9 loop depth10 := jsonb_build_object('x', depth10); end loop;
  depth11 := jsonb_build_object('x', depth10);
  if not base.jsonb_contract_v1(depth10, '{}') or base.jsonb_contract_v1(depth11, '{}') then raise exception 'depth'; end if;
  for i in 1..500 loop deep := jsonb_build_object('x', deep); end loop;
  if base.jsonb_contract_v1(deep, '{}') then raise exception 'deep structure'; end if;
  if not base.jsonb_depth_within_v1('{}', 1) or base.jsonb_depth_within_v1('{"x":[]}', 1)
     or not base.jsonb_depth_within_v1('{"x":[]}', 2) then raise exception 'empty containers'; end if;
  select jsonb_build_object('items', jsonb_agg(1)) into wide from generate_series(1, 10000) as g(n);
  if not base.jsonb_contract_v1(wide, '{}') or base.jsonb_depth_within_v1(wide, 2) then
    raise exception 'wide array';
  end if;
  select jsonb_build_object('promotion_gates', jsonb_agg(jsonb_build_object('gate_key', k, 'required', true))) into policy
    from unnest(array['representative_corpus_observed','matrix_leadfinder_semantic_approval','stable_or_intentionally_provider_specific','query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need','safe_cast_or_coercion_exists','durable_lineage_to_raw_json','privacy_pii_classified']) k;
  if not base.promotion_gates_v1(policy) or base.promotion_gates_v1(jsonb_set(policy, '{promotion_gates,0,gate_key}', '"unknown"'))
     or base.promotion_gates_v1(jsonb_set(policy, '{promotion_gates,0,required}', 'false'))
     or base.promotion_gates_v1(jsonb_set(policy, '{promotion_gates,0}', policy #> '{promotion_gates,1}')) then raise exception 'gate policy'; end if;
  if base.normalize_phone_v1('(11) 98765-4321', 'BR')->>'e164' is distinct from '+5511987654321'
     or base.normalize_phone_v1('612 345 678', 'ES')->>'e164' is distinct from '+34612345678'
     or base.normalize_phone_v1('(202) 555-0123', 'US', '42')->>'version' is distinct from 'v1'
     or base.normalize_phone_v1('(202) 555-0123', 'US', '42')->>'e164' is distinct from '+12025550123'
     or base.normalize_phone_v1('(202) 555-0123', 'US', '42')->>'extension' is distinct from '42'
     or base.normalize_phone_v1('2025550123', null) is not null
     or base.normalize_phone_v1('+0123', 'US') is not null
     or base.normalize_phone_v1('2025550123 ext 42', 'US') is not null then raise exception 'phone'; end if;
  if base.normalize_phone('2025550123') <> '+12025550123' then raise exception 'legacy compatibility'; end if;
end $$;
rollback;
