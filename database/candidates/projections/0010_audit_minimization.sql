-- Experimental opt-in policy for the two JSON payloads only. Existing rows are
-- not scanned or rewritten. The trigger also covers direct INSERT and UPDATE.
create or replace function audit.enforce_minimal_payload_candidate()
returns trigger
language plpgsql
set search_path = pg_catalog
as $$
begin
  if new.changes is null or new.metadata is null
     or jsonb_typeof(new.changes) is distinct from 'object'
     or jsonb_typeof(new.metadata) is distinct from 'object'
     or (new.changes - 'kind') <> '{}'::jsonb
     or (new.metadata - 'origin') <> '{}'::jsonb
     or (new.changes ? 'kind' and new.changes->'kind' not in ('"state_transition"'::jsonb))
     or (new.metadata ? 'origin' and new.metadata->'origin' not in ('"api"'::jsonb, '"service"'::jsonb)) then
    raise exception using errcode = '23514', message = 'audit payload rejected by candidate policy';
  end if;
  return new;
end;
$$;

drop trigger if exists audit_minimal_payload_candidate on audit.log;
create trigger audit_minimal_payload_candidate
before insert or update on audit.log
for each row execute function audit.enforce_minimal_payload_candidate();
