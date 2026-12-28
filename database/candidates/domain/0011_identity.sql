-- Candidate only: apply after base/0004_public_id.sql in an isolated database.
-- Not registered in the installer. No authentication or authorization is provided.
create schema if not exists domain_candidate;

create or replace function domain_candidate.guard_prefix_mapping() returns trigger
language plpgsql as $$
begin
  if tg_op = 'DELETE' then
    raise exception 'immutable_prefix' using errcode = 'P0001';
  end if;
  if (new.prefix, new.schema_name, new.table_name, new.entity_name, new.id_column)
     is distinct from
     (old.prefix, old.schema_name, old.table_name, old.entity_name, old.id_column) then
    raise exception 'immutable_prefix' using errcode = 'P0001';
  end if;
  return new;
end $$;

drop trigger if exists domain_candidate_prefix_guard on base.public_id_prefix_registry;
create trigger domain_candidate_prefix_guard before update or delete on base.public_id_prefix_registry
for each row execute function domain_candidate.guard_prefix_mapping();

create or replace function domain_candidate.validate_new_ref(p_prefix text, p_id uuid)
returns void language plpgsql as $$
declare v_registry base.public_id_prefix_registry%rowtype;
begin
  if p_prefix is null or p_id is null or p_prefix !~ '^[a-z][a-z0-9]{1,31}$'
     or substring(p_id::text from 15 for 1) <> '7'
     or substring(p_id::text from 20 for 1) not in ('8','9','a','b') then
    raise exception 'invalid_reference' using errcode = 'P0001';
  end if;
  select * into v_registry from base.public_id_prefix_registry where prefix = p_prefix for share;
  if not found then raise exception 'invalid_reference' using errcode = 'P0001'; end if;
  if (v_registry.schema_name, v_registry.table_name, v_registry.id_column)
     is distinct from ('domain_candidate'::name, 'entity'::name, 'id'::name) then
    raise exception 'invalid_reference' using errcode = 'P0001';
  end if;
  if not v_registry.active then raise exception 'inactive_prefix' using errcode = 'P0001'; end if;
end $$;

-- A deliberately isolated exemplar; not a replacement for existing domain entities.
create table domain_candidate.entity (
  id uuid primary key,
  prefix text not null references base.public_id_prefix_registry(prefix),
  natural_key text not null,
  value text not null,
  created_by uuid not null,
  updated_by uuid not null,
  version bigint not null default 1 check (version > 0),
  active boolean not null default true,
  deleted boolean not null default false,
  deleted_at timestamptz,
  deleted_by uuid,
  deactivated_at timestamptz,
  check ((not deleted and deleted_at is null and deleted_by is null)
      or (deleted and not active and deleted_at is not null and deleted_by is not null))
);
create unique index domain_candidate_entity_live_key on domain_candidate.entity (natural_key) where not deleted;
create table domain_candidate.audit (
  sequence_id bigint generated always as identity primary key,
  entity_id uuid not null references domain_candidate.entity(id),
  operation text not null,
  actor uuid not null,
  prior_state jsonb not null,
  occurred_at timestamptz not null default transaction_timestamp()
);

-- The caller is a trusted adapter responsible for authentication and permissions.
-- Do not expose table access or these candidate functions to untrusted callers.
create or replace function domain_candidate.create_entity(p_prefix text, p_id uuid, p_key text, p_value text, p_actor uuid)
returns domain_candidate.entity language plpgsql as $$
declare result domain_candidate.entity;
begin
  if p_actor is null then raise exception 'identity_required' using errcode = 'P0001'; end if;
  perform domain_candidate.validate_new_ref(p_prefix, p_id);
  insert into domain_candidate.entity(id, prefix, natural_key, value, created_by, updated_by)
  values (p_id, p_prefix, p_key, p_value, p_actor, p_actor) returning * into result;
  return result;
end $$;

create or replace function domain_candidate.mutate(p_id uuid, p_expected bigint, p_actor uuid, p_operation text, p_value text default null, p_activate boolean default false)
returns domain_candidate.entity language plpgsql as $$
declare old_row domain_candidate.entity; result domain_candidate.entity;
begin
  if p_actor is null then raise exception 'identity_required' using errcode = 'P0001'; end if;
  select * into old_row from domain_candidate.entity where id = p_id for update;
  if not found then raise exception 'not_found' using errcode = 'P0001'; end if;
  if p_expected is null or old_row.version <> p_expected then raise exception 'version_conflict' using errcode = 'P0001'; end if;
  if p_operation not in ('edit', 'delete', 'restore') or p_operation is null
     or (p_operation in ('edit', 'delete') and old_row.deleted)
     or (p_operation = 'restore' and (not old_row.deleted or p_activate is distinct from false))
     or (p_operation = 'edit' and p_value is null) then
    raise exception 'invalid_transition' using errcode = 'P0001';
  end if;
  if p_operation = 'edit' and old_row.value = p_value then return old_row; end if;
  begin
    update domain_candidate.entity set
      value = case when p_operation = 'edit' then p_value else value end,
      active = case when p_operation in ('delete', 'restore') then false else active end,
      deleted = case when p_operation = 'delete' then true when p_operation = 'restore' then false else deleted end,
      deleted_at = case when p_operation = 'delete' then transaction_timestamp() when p_operation = 'restore' then null else deleted_at end,
      deleted_by = case when p_operation = 'delete' then p_actor when p_operation = 'restore' then null else deleted_by end,
      deactivated_at = case when p_operation = 'delete' and active then transaction_timestamp() else deactivated_at end,
      updated_by = p_actor, version = version + 1
    where id = p_id returning * into result;
  exception when unique_violation then
    if p_operation = 'restore' then raise exception 'restore_conflict' using errcode = 'P0001'; end if;
    raise;
  end;
  insert into domain_candidate.audit(entity_id, operation, actor, prior_state)
  values (p_id, p_operation, p_actor, jsonb_build_object(
    'version', old_row.version, 'active', old_row.active, 'deleted', old_row.deleted,
    'deleted_at', old_row.deleted_at, 'deleted_by', old_row.deleted_by,
    'deactivated_at', old_row.deactivated_at, 'updated_by', old_row.updated_by));
  return result;
end $$;
