\echo 'DOM-D: non-destructive retention selection candidate'
\ir ../../candidates/projections/0011_audit_retention_selection.sql
\ir ../../candidates/projections/0011_audit_retention_selection.sql
begin;
-- The fixed dates are synthetic fixtures, not an approved real retention period.
insert into audit.log(id, action, created_at) values
 ('00000000-0000-0000-0000-000000000001','system','2000-01-01 UTC'),
 ('00000000-0000-0000-0000-000000000002','system','2000-01-02 UTC'),
 ('00000000-0000-0000-0000-000000000003','system','2000-01-03 UTC'),
 ('00000000-0000-0000-0000-000000000004','system','2001-01-01 UTC');
do $$ begin
 if exists (select from audit.retention_eligible_ids(10)) then raise exception 'missing policy must deny'; end if;
 begin perform * from audit.retention_eligible_ids(null); raise exception 'null limit accepted'; exception when invalid_parameter_value then null; end;
 begin perform * from audit.retention_eligible_ids(0); raise exception 'zero limit accepted'; exception when invalid_parameter_value then null; end;
end $$;
insert into audit.retention_selection_policy(approved_before,approved_by,approval_reference)
 values ('2001-01-01 UTC','test operator','test approval');
insert into audit.retention_selection_holds values ('00000000-0000-0000-0000-000000000002','test hold');
do $$ begin
 if exists (select from audit.retention_eligible_ids(10)) then raise exception 'global hold must deny'; end if;
end $$;
update audit.retention_selection_policy set global_legal_hold = false;
do $$ declare ids uuid[]; begin
 select array_agg(audit_id order by audit_id) into ids from audit.retention_eligible_ids(10);
 if ids is distinct from array['00000000-0000-0000-0000-000000000001'::uuid,'00000000-0000-0000-0000-000000000003'::uuid] then raise exception 'selection or hold failed: %',ids; end if;
 select array_agg(audit_id) into ids from audit.retention_eligible_ids(1);
 if ids is distinct from array['00000000-0000-0000-0000-000000000001'::uuid] then raise exception 'limit or ordering failed'; end if;
 if (select count(*) from audit.log where id::text like '00000000-0000-0000-0000-00000000000%') <> 4 then raise exception 'selection changed rows'; end if;
end $$;
update audit.retention_selection_policy set approved_before = current_timestamp + interval '1 day';
do $$ begin if exists (select from audit.retention_eligible_ids(10)) then raise exception 'future cutoff must deny'; end if; end $$;
rollback;
do $$ begin
 if exists(select from audit.retention_selection_policy) or exists(select from audit.retention_selection_holds) or exists(select from audit.log where id::text like '00000000-0000-0000-0000-00000000000%') then raise exception 'retention fixture rollback failed'; end if;
end $$;
\echo 'PASS non-destructive retention selection and rollback'
