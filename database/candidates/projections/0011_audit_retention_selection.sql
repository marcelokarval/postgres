-- Opt-in laboratory candidate. This selects IDs only; it never deletes audit records.
-- A trusted operator must maintain the complete legal-hold inventory and policy.
create table if not exists audit.retention_selection_policy (
  singleton boolean primary key default true check (singleton),
  approved_before timestamptz not null check (isfinite(approved_before)),
  approved_by text not null check (length(btrim(approved_by)) > 0),
  approval_reference text not null check (length(btrim(approval_reference)) > 0),
  global_legal_hold boolean not null default true
);
create table if not exists audit.retention_selection_holds (
  audit_id uuid primary key references audit.log(id) on delete restrict,
  hold_reference text not null check (length(btrim(hold_reference)) > 0)
);
revoke all on audit.retention_selection_policy, audit.retention_selection_holds from public;

create or replace function audit.retention_eligible_ids(p_limit integer)
returns table (audit_id uuid)
language plpgsql stable security invoker
set search_path = pg_catalog
as $$
begin
  if p_limit is null or p_limit <= 0 then
    raise exception 'a positive selection limit is required' using errcode = '22023';
  end if;
  return query
    select l.id from audit.log l
    join audit.retention_selection_policy p on p.singleton
    where not p.global_legal_hold
      and p.approved_before <= current_timestamp
      and l.created_at < p.approved_before
      and not exists (select 1 from audit.retention_selection_holds h where h.audit_id = l.id)
    order by l.created_at, l.id
    limit p_limit;
end;
$$;
revoke all on function audit.retention_eligible_ids(integer) from public;
