-- Isolated laboratory candidate; not registered in the DDL installer.
-- Requires a privileged installer in a disposable database. Never expose the
-- installer or owner role to clients; login identity is the trust boundary.
create role tenant_candidate_owner nologin nobypassrls;
create role tenant_candidate_reader nologin nobypassrls;
create role tenant_candidate_writer nologin nobypassrls;
create schema tenant_candidate authorization tenant_candidate_owner;
create schema tenant_candidate_api authorization tenant_candidate_owner;
revoke all on schema tenant_candidate, tenant_candidate_api from public;
grant usage on schema tenant_candidate_api to tenant_candidate_reader, tenant_candidate_writer;

create table tenant_candidate.principal_scope (
  login_role name primary key,
  tenant_id text not null check (tenant_id <> '')
);
create table tenant_candidate.global_area (
  code text primary key,
  label text not null
);
create table tenant_candidate.private_record (
  tenant_id text not null,
  id text not null,
  value text not null,
  primary key (tenant_id, id)
);
alter table tenant_candidate.principal_scope owner to tenant_candidate_owner;
alter table tenant_candidate.global_area owner to tenant_candidate_owner;
alter table tenant_candidate.private_record owner to tenant_candidate_owner;
alter table tenant_candidate.private_record enable row level security;
alter table tenant_candidate.private_record force row level security;

-- session_user is the authenticated connection, unaffected by SET ROLE or app.*.
-- Each login maps to one tenant; shared pool logins are explicitly unsupported.
create function tenant_candidate.scope() returns text language plpgsql stable
security definer set search_path = pg_catalog, tenant_candidate as $$
declare result text;
begin
  select tenant_id into result from tenant_candidate.principal_scope where login_role = session_user;
  if result is null then raise exception 'tenant_identity_required' using errcode = '42501'; end if;
  return result;
end $$;
alter function tenant_candidate.scope() owner to tenant_candidate_owner;
revoke all on function tenant_candidate.scope() from public;
create policy tenant_isolation on tenant_candidate.private_record
  for all to tenant_candidate_owner
  using (tenant_id = tenant_candidate.scope())
  with check (tenant_id = tenant_candidate.scope());

-- Functions are the only exposed surface, have a fixed search path and execute
-- as a non-bypass owner subject to FORCE RLS. No raw table grants to clients.
create function tenant_candidate_api.list_records()
returns table(id text, value text) language sql stable security definer
set search_path = pg_catalog, tenant_candidate as $$
  select r.id, r.value from tenant_candidate.private_record r
  where r.tenant_id = tenant_candidate.scope() order by r.id
$$;
create function tenant_candidate_api.put_record(p_id text, p_value text)
returns void language sql security definer
set search_path = pg_catalog, tenant_candidate as $$
  insert into tenant_candidate.private_record(tenant_id,id,value)
  values (tenant_candidate.scope(),p_id,p_value)
  on conflict (tenant_id,id) do update set value = excluded.value
$$;
create function tenant_candidate_api.list_areas()
returns table(code text, label text) language sql stable security definer
set search_path = pg_catalog, tenant_candidate as $$
  select a.code, a.label from tenant_candidate.global_area a
  where tenant_candidate.scope() is not null order by a.code
$$;
alter function tenant_candidate_api.list_records() owner to tenant_candidate_owner;
alter function tenant_candidate_api.put_record(text,text) owner to tenant_candidate_owner;
alter function tenant_candidate_api.list_areas() owner to tenant_candidate_owner;
revoke all on all functions in schema tenant_candidate_api from public;
grant execute on function tenant_candidate_api.list_records(), tenant_candidate_api.list_areas() to tenant_candidate_reader, tenant_candidate_writer;
grant execute on function tenant_candidate_api.put_record(text,text) to tenant_candidate_writer;
