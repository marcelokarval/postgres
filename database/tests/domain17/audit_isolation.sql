-- test_pool.sql has committed A's req-a event and rolled back B's event.
-- Use the real non-bypass owner and FORCE RLS, without an explicit tenant
-- predicate, to ensure the audit policy itself restricts rows.
create function pool_candidate_api.proof_audit() returns table(tenant text, principal text, request_id text, record_id text)
language sql security definer set search_path = pg_catalog, pool_candidate as $$
 select a.tenant, a.principal, a.request_id, a.record_id from pool_candidate.audit a
$$;
alter function pool_candidate_api.proof_audit() owner to pool_candidate_owner;
revoke all on function pool_candidate_api.proof_audit() from public;
grant execute on function pool_candidate_api.proof_audit() to pool_candidate_writer;

begin;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('bob','b','wb','req-b-audit');
set local role pool_candidate_writer;
do $$ begin
 if exists (select 1 from pool_candidate_api.proof_audit()) then raise exception 'B observed A audit'; end if;
 perform pool_candidate_api.put_record('b-audit','B');
 if (select count(*) from pool_candidate_api.proof_audit()) <> 1 or
    not exists (select 1 from pool_candidate_api.proof_audit() where tenant='b' and principal='bob' and request_id='req-b-audit' and record_id='b-audit') then
   raise exception 'B audit attribution/isolation failed';
 end if;
end $$;
commit;
begin;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('alice','a','wa','req-a-audit');
set local role pool_candidate_writer;
do $$ begin
 if (select count(*) from pool_candidate_api.proof_audit()) <> 1 or
    not exists (select 1 from pool_candidate_api.proof_audit() where tenant='a' and principal='alice' and request_id='req-a' and record_id='two') then
   raise exception 'A audit attribution/isolation failed';
 end if;
end $$;
commit;
