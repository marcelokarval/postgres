-- Experimental, opt-in laboratory candidate; requires base/0006 and 0013.
-- Hash scope: UTF-8 bytes of PostgreSQL jsonb::text, not original wire bytes.
create or replace function base.envelope_check_v1(
  payload jsonb, contract_id text, contract_version text, schema_hash text,
  expected_id text, expected_version text, expected_hash text,
  required_types jsonb, max_bytes integer default 65536, max_depth integer default 10
) returns text language plpgsql immutable as $$
begin
  if contract_id is null or contract_id = '' or contract_version is null or contract_version = ''
     or expected_id is null or expected_id = '' or expected_version is null or expected_version = ''
     or contract_id <> expected_id or contract_version <> expected_version then
    return 'unknown_contract_version';
  end if;
  if schema_hash is null or expected_hash is null or schema_hash !~ '^[0-9a-f]{64}$'
     or expected_hash !~ '^[0-9a-f]{64}$' or schema_hash <> expected_hash then
    return 'schema_hash_mismatch';
  end if;
  if not base.jsonb_contract_v1(payload, required_types, max_bytes, max_depth) then
    return 'invalid_payload';
  end if;
  return 'valid';
end $$;

create or replace function base.jsonb_sha256_v1(value jsonb)
returns text language sql immutable strict as $$
  select encode(sha256(convert_to(value::text, 'UTF8')), 'hex')
$$;

-- Pure decision only: evaluation objects are keyed by canonical gate name and
-- carry status, evidence_version. The caller must authenticate evidence/review.
create or replace function base.promotion_decision_v1(
  policy jsonb, evaluations jsonb, candidate_version text,
  evaluation_result text, review_version text, review_approved boolean
) returns text language plpgsql immutable as $$
declare gate jsonb; item jsonb; key_name text; status text;
begin
  if not base.promotion_gates_v1(policy) then return 'invalid_policy'; end if;
  if candidate_version is null or candidate_version = '' then return 'invalid_version'; end if;
  if jsonb_typeof(evaluations) is distinct from 'object' then return 'pending_evaluations'; end if;
  if (select count(*) from jsonb_object_keys(evaluations)) <> 7 then return 'pending_evaluations'; end if;
  for gate in select value from jsonb_array_elements(policy->'promotion_gates') loop
    key_name := gate->>'gate_key'; item := evaluations->key_name;
    if jsonb_typeof(item) is distinct from 'object' then return 'pending_evaluations'; end if;
    if jsonb_typeof(item->'status') is distinct from 'string' then return 'pending_evaluations'; end if;
    status := item->>'status';
    if status = 'not_applicable' then return 'invalid_required_not_applicable'; end if;
    if status not in ('not_evaluated', 'failed', 'blocked', 'passed') then return 'invalid_status'; end if;
    if status <> 'passed' then return 'pending_' || status; end if;
    if jsonb_typeof(item->'evidence_version') is distinct from 'string'
       or item->>'evidence_version' is distinct from candidate_version then return 'pending_stale_evidence'; end if;
  end loop;
  if evaluation_result is distinct from 'pass' then return 'pending_result'; end if;
  if review_approved is distinct from true or review_version is distinct from candidate_version then return 'pending_review'; end if;
  return 'eligible';
end $$;
