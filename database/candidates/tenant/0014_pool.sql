-- Isolated pool laboratory; install only in a disposable database as a privileged operator.
create role pool_candidate_owner nologin nobypassrls;
create role pool_candidate_adapter nologin nobypassrls;
create role pool_candidate_reader nologin nobypassrls;
create role pool_candidate_writer nologin nobypassrls;
create schema pool_candidate authorization pool_candidate_owner;
create schema pool_candidate_api authorization pool_candidate_owner;
revoke all on schema pool_candidate, pool_candidate_api from public;
grant usage on schema pool_candidate_api to pool_candidate_adapter, pool_candidate_reader, pool_candidate_writer;

-- Maintained solely by a trusted administrator, not by the adapter or clients.
create table pool_candidate.membership (
 principal text not null, tenant text not null, workspace text not null,
 primary key (principal, tenant, workspace),
 check (principal <> '' and tenant <> '' and workspace <> '')
);
create table pool_candidate.context (
 xid xid8 primary key, backend integer not null,
 principal text not null, tenant text not null, workspace text not null,
 request_id text not null
);
create table pool_candidate.record (
 tenant text not null, workspace text not null, id text not null, value text not null,
 primary key (tenant, workspace, id)
);
create table pool_candidate.audit (
 tenant text not null, workspace text not null, principal text not null,
 request_id text not null, record_id text not null
);
alter table pool_candidate.membership owner to pool_candidate_owner;
alter table pool_candidate.context owner to pool_candidate_owner;
alter table pool_candidate.record owner to pool_candidate_owner;
alter table pool_candidate.audit owner to pool_candidate_owner;

-- xid8 is database-wide and epoch-qualified. Context rows are deleted at commit;
-- abort rolls them back. Backend additionally ties lookup to the physical session.
create function pool_candidate.cleanup() returns trigger language plpgsql security definer
set search_path = pg_catalog, pool_candidate as $$
begin
 delete from pool_candidate.context where xid = new.xid and backend = new.backend;
 return null;
end $$;
alter function pool_candidate.cleanup() owner to pool_candidate_owner;
create constraint trigger cleanup_context after insert on pool_candidate.context
deferrable initially deferred for each row execute function pool_candidate.cleanup();

create function pool_candidate.scope() returns pool_candidate.context language plpgsql volatile security definer
set search_path = pg_catalog, pool_candidate as $$
declare c pool_candidate.context;
begin
 select * into c from pool_candidate.context where xid = pg_current_xact_id() and backend = pg_backend_pid();
 if not found then raise exception 'pool_context_required' using errcode = '42501'; end if;
 return c;
end $$;
alter function pool_candidate.scope() owner to pool_candidate_owner;

-- Only the trusted adapter may call this function. It must authenticate the
-- principal outside SQL; membership verifies the requested scope, not identity.
create function pool_candidate_api.initialize(p_principal text, p_tenant text, p_workspace text, p_request_id text)
returns void language plpgsql security definer set search_path = pg_catalog, pool_candidate as $$
begin
 if p_principal is null or p_tenant is null or p_workspace is null or p_request_id is null
    or btrim(p_request_id) = '' or not exists (
      select 1 from pool_candidate.membership m where m.principal = p_principal
      and m.tenant = p_tenant and m.workspace = p_workspace) then
   raise exception 'pool_invalid_identity_or_scope' using errcode = '42501';
 end if;
 -- Transaction advisory marker also survives an early SET CONSTRAINTS IMMEDIATE.
 if exists (select 1 from pg_catalog.pg_locks where locktype = 'advisory'
   and pid = pg_backend_pid() and classid = 1413829452::oid
   and objid = pg_backend_pid()::oid and objsubid = 2 and granted) then
   raise exception 'pool_context_already_initialized' using errcode = '42501';
 end if;
 perform pg_catalog.pg_advisory_xact_lock(1413829452, pg_backend_pid());
 insert into pool_candidate.context values (pg_current_xact_id(), pg_backend_pid(), p_principal, p_tenant, p_workspace, p_request_id);
end $$;
alter function pool_candidate_api.initialize(text,text,text,text) owner to pool_candidate_owner;

alter table pool_candidate.record enable row level security;
alter table pool_candidate.record force row level security;
alter table pool_candidate.audit enable row level security;
alter table pool_candidate.audit force row level security;
create policy record_scope on pool_candidate.record for all to pool_candidate_owner
 using (tenant = (pool_candidate.scope()).tenant and workspace = (pool_candidate.scope()).workspace)
 with check (tenant = (pool_candidate.scope()).tenant and workspace = (pool_candidate.scope()).workspace);
create policy audit_scope on pool_candidate.audit for all to pool_candidate_owner
 using (tenant = (pool_candidate.scope()).tenant and workspace = (pool_candidate.scope()).workspace)
 with check (tenant = (pool_candidate.scope()).tenant and workspace = (pool_candidate.scope()).workspace);

create function pool_candidate_api.list_records() returns table(id text, value text)
language plpgsql volatile security definer set search_path = pg_catalog, pool_candidate as $$
declare c pool_candidate.context;
begin
 c := pool_candidate.scope();
 return query select r.id, r.value from pool_candidate.record r
 where r.tenant = c.tenant and r.workspace = c.workspace order by r.id;
end $$;
create function pool_candidate_api.put_record(p_id text, p_value text) returns void
language plpgsql security definer set search_path = pg_catalog, pool_candidate as $$
declare c pool_candidate.context;
begin
 c := pool_candidate.scope();
 insert into pool_candidate.record values (c.tenant, c.workspace, p_id, p_value)
 on conflict (tenant, workspace, id) do update set value = excluded.value;
 insert into pool_candidate.audit values (c.tenant, c.workspace, c.principal, c.request_id, p_id);
end $$;
create function pool_candidate_api.status() returns table(principal text, tenant text, workspace text, request_id text, record_count bigint)
language plpgsql volatile security definer set search_path = pg_catalog, pool_candidate as $$
declare c pool_candidate.context;
begin
 c := pool_candidate.scope();
 return query select c.principal, c.tenant, c.workspace, c.request_id, count(*) from pool_candidate.record r
 where r.tenant = c.tenant and r.workspace = c.workspace;
end $$;
alter function pool_candidate_api.list_records() owner to pool_candidate_owner;
alter function pool_candidate_api.put_record(text,text) owner to pool_candidate_owner;
alter function pool_candidate_api.status() owner to pool_candidate_owner;
create view pool_candidate_api.records with (security_barrier = true) as select * from pool_candidate_api.list_records();
alter view pool_candidate_api.records owner to pool_candidate_owner;
revoke all on all functions in schema pool_candidate from public;
revoke all on all functions in schema pool_candidate_api from public;
grant execute on function pool_candidate_api.initialize(text,text,text,text) to pool_candidate_adapter;
grant execute on function pool_candidate_api.list_records(), pool_candidate_api.status() to pool_candidate_reader, pool_candidate_writer;
grant select on pool_candidate_api.records to pool_candidate_reader, pool_candidate_writer;
grant execute on function pool_candidate_api.put_record(text,text) to pool_candidate_writer;
