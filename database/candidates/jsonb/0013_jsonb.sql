-- Experimental candidate: requires base/0006 and base/0007; not installed by base.
-- v1 describes a deliberately small structural contract, not JSON Schema.
-- Bounded traversal; only the first level beyond the limit needs inspection.
-- Like jsonb_max_depth, scalars and empty containers have depth 1.
create or replace function base.jsonb_depth_within_v1(value jsonb, max_depth integer)
returns boolean language sql immutable as $$
  with recursive nodes(node, depth) as (
    select value, 1::bigint
    where value is not null and max_depth >= 1
    union all
    select children.node, nodes.depth + 1
    from nodes
    cross join lateral (
      select e.value as node from jsonb_each(
        case when jsonb_typeof(nodes.node) = 'object' then nodes.node else '{}'::jsonb end
      ) e
      union all
      select e.value from jsonb_array_elements(
        case when jsonb_typeof(nodes.node) = 'array' then nodes.node else '[]'::jsonb end
      ) e
    ) children
    where nodes.depth <= max_depth
  )
  select value is not null and max_depth is not null and max_depth >= 1
    and not exists (select 1 from nodes where depth > max_depth)
$$;

create or replace function base.jsonb_contract_v1(
  value jsonb, required_types jsonb, max_bytes integer default 65536,
  max_depth integer default 10
) returns boolean language plpgsql immutable as $$
declare field record;
begin
  if value is null or jsonb_typeof(value) <> 'object'
     or required_types is null or jsonb_typeof(required_types) <> 'object'
     or max_bytes is null or max_bytes < 0 or max_depth is null or max_depth < 1 then
    return false;
  end if;
  if not base.jsonb_size_ok(value, max_bytes) or not base.jsonb_depth_within_v1(value, max_depth) then
    return false;
  end if;
  for field in select e.key, e.value as expected from jsonb_each(required_types) as e loop
    if jsonb_typeof(field.expected) <> 'string'
       or (field.expected #>> '{}') not in ('object','array','string','number','boolean','null')
       or not (value ? field.key)
       or jsonb_typeof(value -> field.key) is distinct from (field.expected #>> '{}') then
      return false;
    end if;
  end loop;
  return true;
end $$;

-- Validates the seven canonical required gates, independently of their evaluation.
create or replace function base.promotion_gates_v1(policy jsonb)
returns boolean language plpgsql immutable as $$
declare gates jsonb; item jsonb; seen text[] := '{}'; key_name text;
  canonical constant text[] := array['representative_corpus_observed', 'matrix_leadfinder_semantic_approval',
    'stable_or_intentionally_provider_specific', 'query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need',
    'safe_cast_or_coercion_exists', 'durable_lineage_to_raw_json', 'privacy_pii_classified'];
begin
  if jsonb_typeof(policy) is distinct from 'object' then return false; end if;
  gates := policy -> 'promotion_gates';
  if jsonb_typeof(gates) is distinct from 'array' then return false; end if;
  if jsonb_array_length(gates) <> 7 then return false; end if;
  for item in select value from jsonb_array_elements(gates) loop
    if jsonb_typeof(item) is distinct from 'object' or jsonb_typeof(item->'gate_key') is distinct from 'string'
       or item->'required' is distinct from 'true'::jsonb then return false; end if;
    key_name := item->>'gate_key';
    if not (key_name = any(canonical)) or key_name = any(seen) then return false; end if;
    seen := array_append(seen, key_name);
  end loop;
  return true;
end $$;

-- Conservative format normalization, not a numbering-plan or assignment validator.
-- Extension is a separate argument so it cannot accidentally become subscriber digits.
create or replace function base.normalize_phone_v1(value text, region text, extension text default null)
returns jsonb language plpgsql immutable as $$
declare digits text; international boolean; cc text;
begin
  if value is null or btrim(value) = '' or value !~ '^\+?[0-9 ()-]+$'
     or (extension is not null and extension !~ '^[0-9]{1,10}$') then return null; end if;
  international := left(value, 1) = '+';
  digits := regexp_replace(value, '[^0-9]', '', 'g');
  if international then
    if digits !~ '^[1-9][0-9]{7,14}$' then return null; end if;
  else
    cc := case upper(region) when 'BR' then '55' when 'US' then '1' when 'ES' then '34' else null end;
    if cc is null then return null; end if;
    if (cc = '55' and digits !~ '^[1-9][0-9]{9,10}$')
       or (cc = '1' and digits !~ '^[2-9][0-9]{2}[2-9][0-9]{6}$')
       or (cc = '34' and digits !~ '^[6-9][0-9]{8}$') then return null; end if;
    digits := cc || digits;
  end if;
  return jsonb_build_object('version', 'v1', 'e164', '+' || digits, 'extension', extension);
end $$;
