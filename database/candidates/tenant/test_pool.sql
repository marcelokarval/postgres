-- Disposable database; this script deliberately commits to test pool reuse.
insert into pool_candidate.membership values ('alice','a','wa'),('bob','b','wb');
insert into pool_candidate.record values ('a','wa','one','A'),('a','other','one','other workspace'),('b','wb','one','B');
-- Probe uses the actual non-bypass owner to exercise FORCE RLS independently of the facade filters.
create function pool_candidate_api.test_cross_write() returns void language sql security definer
set search_path = pg_catalog, pool_candidate as $$
 insert into pool_candidate.record values ('b','wb','forbidden','x')
$$;
alter function pool_candidate_api.test_cross_write() owner to pool_candidate_owner;
revoke all on function pool_candidate_api.test_cross_write() from public;
grant execute on function pool_candidate_api.test_cross_write() to pool_candidate_writer;
create function pool_candidate_api.test_rls_count() returns bigint language sql security definer
set search_path = pg_catalog, pool_candidate as $$ select count(*) from pool_candidate.record $$;
alter function pool_candidate_api.test_rls_count() owner to pool_candidate_owner;
revoke all on function pool_candidate_api.test_rls_count() from public;
grant execute on function pool_candidate_api.test_rls_count() to pool_candidate_writer;

-- Same physical session: A commits, B rolls back, then A and B alternate again.
begin;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('alice','a','wa','req-a');
set local role pool_candidate_writer;
do $$ begin
 if (select value from pool_candidate_api.records) <> 'A' then raise exception 'view A'; end if;
 if pool_candidate_api.test_rls_count() <> 1 then raise exception 'RLS read isolation'; end if;
 if (select tenant || ':' || principal || ':' || request_id from pool_candidate_api.status()) <> 'a:alice:req-a' then raise exception 'status A'; end if;
 perform set_config('app.tenant_id','b',true);
 if (select value from pool_candidate_api.list_records()) <> 'A' then raise exception 'GUC forgery'; end if;
 perform pool_candidate_api.put_record('two','A2');
 begin perform pool_candidate_api.test_cross_write(); raise exception 'RLS cross-write'; exception when insufficient_privilege then null; end;
 begin perform pool_candidate_api.initialize('bob','b','wb','forged'); raise exception 'writer initialized'; exception when insufficient_privilege then null; end;
 begin perform * from pool_candidate.context; raise exception 'context exposed'; exception when insufficient_privilege then null; end;
 begin perform * from pool_candidate.record; raise exception 'record exposed'; exception when insufficient_privilege then null; end;
 begin perform * from pool_candidate.audit; raise exception 'audit exposed'; exception when insufficient_privilege then null; end;
end $$;
set local role pool_candidate_adapter;
do $$ begin
 begin perform pool_candidate_api.initialize('bob','b','wb','other'); raise exception 'scope changed'; exception when insufficient_privilege then null; end;
 begin perform pool_candidate_api.initialize('alice','a','wa','req-a'); raise exception 'initialized twice'; exception when insufficient_privilege then null; end;
end $$;
commit;

begin;
set local role pool_candidate_writer;
do $$ begin
 begin perform * from pool_candidate_api.list_records(); raise exception 'context survived commit'; exception when insufficient_privilege then null; end;
 begin perform * from pool_candidate_api.records; raise exception 'view without context'; exception when insufficient_privilege then null; end;
 begin perform * from pool_candidate_api.status(); raise exception 'status without context'; exception when insufficient_privilege then null; end;
 begin perform pool_candidate_api.put_record('bad','x'); raise exception 'write without context'; exception when insufficient_privilege then null; end;
end $$;
set local role pool_candidate_adapter;
do $$ begin
 begin perform pool_candidate_api.initialize('alice','b','wb','forged'); raise exception 'invalid membership'; exception when insufficient_privilege then null; end;
 begin perform pool_candidate_api.initialize('bob','b','wb',''); raise exception 'empty request'; exception when insufficient_privilege then null; end;
end $$;
select pool_candidate_api.initialize('bob','b','wb','req-b-rollback');
set local role pool_candidate_writer;
do $$ begin
 if (select value from pool_candidate_api.records) <> 'B' then raise exception 'view B'; end if;
 if (select request_id from pool_candidate_api.status()) <> 'req-b-rollback' then raise exception 'request B'; end if;
 perform pool_candidate_api.put_record('rollback','B2');
end $$;
rollback;

begin;
set local role pool_candidate_reader;
do $$ begin
 begin perform * from pool_candidate_api.records; raise exception 'context survived rollback'; exception when insufficient_privilege then null; end;
 begin perform pool_candidate_api.initialize('alice','a','wa','bad'); raise exception 'reader initialized'; exception when insufficient_privilege then null; end;
end $$;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('alice','a','wa','req-a2');
set local role pool_candidate_reader;
do $$ begin
 if (select count(*) from pool_candidate_api.records) <> 2 then raise exception 'A after rollback'; end if;
 if (select request_id from pool_candidate_api.status()) <> 'req-a2' then raise exception 'A request'; end if;
 begin perform pool_candidate_api.put_record('bad','x'); raise exception 'reader wrote'; exception when insufficient_privilege then null; end;
end $$;
commit;

begin;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('bob','b','wb','req-b2');
set local role pool_candidate_writer;
do $$ begin
 if (select count(*) from pool_candidate_api.records) <> 1 or (select value from pool_candidate_api.records) <> 'B' then raise exception 'B after rollback'; end if;
 if (select tenant || ':' || request_id from pool_candidate_api.status()) <> 'b:req-b2' then raise exception 'B status'; end if;
end $$;
commit;
-- Verify cleanup and audit attribution as installer.
do $$ begin
 if exists (select 1 from pool_candidate.context) then raise exception 'context leaked'; end if;
 if (select count(*) from pool_candidate.audit) <> 1 or not exists (select 1 from pool_candidate.audit where tenant='a' and principal='alice' and request_id='req-a' and record_id='two') then raise exception 'audit or rollback'; end if;
end $$;
-- Even forcing deferred cleanup cannot permit a second initialization.
begin;
set local role pool_candidate_adapter;
select pool_candidate_api.initialize('alice','a','wa','forced');
set constraints all immediate;
do $$ begin
 begin perform pool_candidate_api.initialize('bob','b','wb','second'); raise exception 'reinitialized after cleanup'; exception when insufficient_privilege then null; end;
end $$;
rollback;
