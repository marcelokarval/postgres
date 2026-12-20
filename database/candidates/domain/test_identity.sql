-- Run after base/0004_public_id.sql and candidate 0011; no persistent fixture data.
begin;
select base.register_public_id_prefix('tc', 'domain_candidate', 'entity', 'test', 'id');
select base.register_public_id_prefix('td', 'domain_candidate', 'other', 'test', 'id');
select base.register_public_id_prefix('te', 'domain_candidate', 'entity', 'test', 'other_id');
do $$
declare
  a constant uuid := 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
  b constant uuid := 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
  id1 constant uuid := '018f0000-0000-7000-8000-000000000001';
  id2 constant uuid := '018f0000-0000-7000-8000-000000000002';
  r domain_candidate.entity; n integer; old_time timestamptz;
begin
  begin
    perform domain_candidate.create_entity('td', id2, 'bad', 'x', a);
    raise exception 'expected invalid_reference for relation';
  exception when raise_exception then if sqlerrm <> 'invalid_reference' then raise; end if; end;
  begin
    perform domain_candidate.create_entity('te', id2, 'bad', 'x', a);
    raise exception 'expected invalid_reference for column';
  exception when raise_exception then if sqlerrm <> 'invalid_reference' then raise; end if; end;
  perform domain_candidate.create_entity('tc', id1, 'key', 'initial', a);
  begin
    perform domain_candidate.create_entity('tc', a, 'bad', 'x', a);
    raise exception 'expected invalid_reference';
  exception when raise_exception then if sqlerrm <> 'invalid_reference' then raise; end if; end;
  begin
    perform domain_candidate.create_entity('tc', '018f0000-0000-7000-0000-000000000003', 'bad', 'x', a);
    raise exception 'expected invalid_reference';
  exception when raise_exception then if sqlerrm <> 'invalid_reference' then raise; end if; end;
  begin
    perform domain_candidate.create_entity('tc', id2, 'bad', 'x', null);
    raise exception 'expected identity_required';
  exception when raise_exception then if sqlerrm <> 'identity_required' then raise; end if; end;
  begin
    update base.public_id_prefix_registry set table_name = 'other' where prefix = 'tc';
    raise exception 'expected immutable_prefix';
  exception when raise_exception then if sqlerrm <> 'immutable_prefix' then raise; end if; end;
  begin
    delete from base.public_id_prefix_registry where prefix = 'tc';
    raise exception 'expected immutable_prefix';
  exception when raise_exception then if sqlerrm <> 'immutable_prefix' then raise; end if; end;
  update base.public_id_prefix_registry set active = false where prefix = 'tc';
  select count(*) into n from base.resolve_public_ref('tc_' || a::text) where object_id = a and not active;
  if n <> 1 then raise exception 'legacy reference lost'; end if;
  begin
    perform domain_candidate.create_entity('tc', id2, 'bad', 'x', a);
    raise exception 'expected inactive_prefix';
  exception when raise_exception then if sqlerrm <> 'inactive_prefix' then raise; end if; end;
  update base.public_id_prefix_registry set active = true where prefix = 'tc';
  r := domain_candidate.mutate(id1, 1, b, 'edit', 'edited');
  if r.created_by <> a or r.updated_by <> b or r.version <> 2 then raise exception 'actor/version mismatch'; end if;
  r := domain_candidate.mutate(id1, 2, b, 'edit', 'edited');
  if r.version <> 2 then raise exception 'no-op incremented version'; end if;
  begin
    perform domain_candidate.mutate(id1, 1, a, 'edit', 'stale');
    raise exception 'expected version_conflict';
  exception when raise_exception then if sqlerrm <> 'version_conflict' then raise; end if; end;
  begin
    perform domain_candidate.mutate(id1, 2, null, 'delete');
    raise exception 'expected identity_required';
  exception when raise_exception then if sqlerrm <> 'identity_required' then raise; end if; end;
  -- A PL/pgSQL exception block rolls back its subtransaction, including audit.
  begin
    perform domain_candidate.mutate(id1, 2, b, 'delete');
    raise exception 'rollback fixture';
  exception when raise_exception then if sqlerrm <> 'rollback fixture' then raise; end if; end;
  select * into r from domain_candidate.entity where id = id1;
  select count(*) into n from domain_candidate.audit where entity_id = id1;
  if r.deleted or r.version <> 2 or n <> 1 then raise exception 'rollback failed'; end if;
  r := domain_candidate.mutate(id1, 2, b, 'delete');
  if not r.deleted or r.active or r.deleted_by is distinct from b or r.deleted_at is distinct from transaction_timestamp()
     or r.deactivated_at is distinct from r.deleted_at or r.version <> 3 then raise exception 'delete mismatch'; end if;
  select count(*) into n from domain_candidate.audit where entity_id = id1 and operation = 'delete' and prior_state->>'deleted' = 'false';
  if n <> 1 then raise exception 'missing prestate'; end if;
  select count(*) into n from domain_candidate.audit where prior_state ? 'value' or prior_state ? 'natural_key';
  if n <> 0 then raise exception 'audit leaked content'; end if;
  old_time := r.deactivated_at;
  perform domain_candidate.create_entity('tc', id2, 'key', 'occupied', a);
  begin
    perform domain_candidate.mutate(id1, 3, b, 'restore');
    raise exception 'expected restore_conflict';
  exception when raise_exception then if sqlerrm <> 'restore_conflict' then raise; end if; end;
  begin
    perform domain_candidate.mutate(id1, 3, b, 'restore', null, true);
    raise exception 'expected invalid_transition';
  exception when raise_exception then if sqlerrm <> 'invalid_transition' then raise; end if; end;
  perform domain_candidate.mutate(id2, 1, a, 'delete');
  r := domain_candidate.mutate(id1, 3, b, 'restore');
  if r.id <> id1 or r.deleted or r.active or r.deleted_at is not null or r.deleted_by is not null
     or r.deactivated_at is distinct from old_time or r.version <> 4 then raise exception 'restore mismatch'; end if;
  r := domain_candidate.mutate(id1, 4, b, 'delete');
  if r.deactivated_at is distinct from old_time then raise exception 'inactive interval lost'; end if;
end $$;
rollback;
