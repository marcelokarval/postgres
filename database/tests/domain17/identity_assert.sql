-- Additional explicit no-mutation checks for the two DOM-A exceptions.
begin;
select base.register_public_id_prefix('da', 'domain_candidate', 'entity', 'domain17', 'id');
do $$
declare
 a constant uuid := 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
 b constant uuid := 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
 id1 constant uuid := '018f0000-0000-7000-8000-000000000001';
 id2 constant uuid := '018f0000-0000-7000-8000-000000000002';
 before_row domain_candidate.entity; after_row domain_candidate.entity;
 before_audit bigint;
begin
 perform domain_candidate.create_entity('da', id1, 'key', 'original', a);
 perform domain_candidate.mutate(id1, 1, b, 'edit', 'updated');
 select * into strict before_row from domain_candidate.entity where id = id1;
 if before_row.created_by is distinct from a or before_row.updated_by is distinct from b or before_row.version is distinct from 2 then
   raise exception 'DOM-A attribution/version failed';
 end if;
 select count(*) into before_audit from domain_candidate.audit;
 begin
   perform domain_candidate.mutate(id1, 1, a, 'edit', 'stale');
   raise exception 'expected version_conflict';
 exception when raise_exception then if sqlerrm <> 'version_conflict' then raise; end if; end;
 select * into strict after_row from domain_candidate.entity where id = id1;
 if after_row is distinct from before_row or (select count(*) from domain_candidate.audit) <> before_audit then
   raise exception 'stale update changed data or audit';
 end if;
 update base.public_id_prefix_registry set active = false where prefix = 'da';
 begin
   perform domain_candidate.create_entity('da', id2, 'other', 'value', a);
   raise exception 'expected inactive_prefix';
 exception when raise_exception then if sqlerrm <> 'inactive_prefix' then raise; end if; end;
 select * into strict after_row from domain_candidate.entity where id = id1;
 if after_row is distinct from before_row or exists (select 1 from domain_candidate.entity where id = id2)
    or (select count(*) from domain_candidate.audit) <> before_audit then
   raise exception 'inactive prefix changed data or audit';
 end if;
end $$;
rollback;
