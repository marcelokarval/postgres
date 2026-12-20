-- Everything in one transaction; role changes and fixtures are rolled back.
begin;
create role tenant_test_a login;
create role tenant_test_b login;
create role tenant_test_reader login;
create role tenant_test_unknown login;
grant tenant_candidate_writer to tenant_test_a, tenant_test_b, tenant_test_unknown;
grant tenant_candidate_reader to tenant_test_reader;
insert into tenant_candidate.principal_scope values ('tenant_test_a','a'),('tenant_test_b','b'),('tenant_test_reader','a');
insert into tenant_candidate.global_area values ('BR','Brasil');
insert into tenant_candidate.private_record values ('a','one','A'),('b','one','B');
-- Test-only probe running as the same RLS-subject owner as the facade.
create function tenant_candidate_api.test_cross_write() returns void language sql security definer
set search_path = pg_catalog, tenant_candidate as $$
 insert into tenant_candidate.private_record values ('b','forbidden','x')
$$;
alter function tenant_candidate_api.test_cross_write() owner to tenant_candidate_owner;
revoke all on function tenant_candidate_api.test_cross_write() from public;
grant execute on function tenant_candidate_api.test_cross_write() to tenant_candidate_writer;
set session authorization tenant_test_a;
do $$ begin
 if (select count(*) from tenant_candidate_api.list_records()) <> 1 or (select value from tenant_candidate_api.list_records()) <> 'A' then raise exception 'A isolation'; end if;
 if (select count(*) from tenant_candidate_api.list_areas()) <> 1 then raise exception 'global area'; end if;
 perform set_config('app.tenant_id','b',true);
 if (select value from tenant_candidate_api.list_records()) <> 'A' then raise exception 'forged context'; end if;
 perform tenant_candidate_api.put_record('two','A2');
 begin perform tenant_candidate_api.test_cross_write(); raise exception 'cross-tenant write allowed'; exception when insufficient_privilege then null; end;
 begin perform * from tenant_candidate.private_record; raise exception 'raw table exposed'; exception when insufficient_privilege then null; end;
end $$;
reset session authorization;
set session authorization tenant_test_b;
do $$ begin
 if (select count(*) from tenant_candidate_api.list_records()) <> 1 or (select value from tenant_candidate_api.list_records()) <> 'B' then raise exception 'B isolation'; end if;
 perform tenant_candidate_api.put_record('two','B2');
end $$;
reset session authorization;
set session authorization tenant_test_reader;
do $$ begin
 if (select count(*) from tenant_candidate_api.list_records()) <> 2 then raise exception 'reader scope'; end if;
 begin perform tenant_candidate_api.put_record('bad','x'); raise exception 'reader wrote'; exception when insufficient_privilege then null; end;
end $$;
reset session authorization;
set session authorization tenant_test_unknown;
do $$ begin
 begin perform * from tenant_candidate_api.list_records(); raise exception 'missing identity accepted'; exception when insufficient_privilege then null; end;
 begin perform tenant_candidate_api.put_record('bad','x'); raise exception 'missing identity wrote'; exception when insufficient_privilege then null; end;
end $$;
reset session authorization;
set session authorization tenant_test_b;
do $$ begin
 if (select count(*) from tenant_candidate_api.list_records()) <> 2 then raise exception 'unexpected B mutation'; end if;
end $$;
reset session authorization;
rollback;
