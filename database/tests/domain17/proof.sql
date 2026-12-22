\set ON_ERROR_STOP on
-- Only for a freshly created disposable PostgreSQL 18 database/cluster.
\if :{?domain17_disposable}
\else
  DO $$ BEGIN RAISE EXCEPTION 'Refusing: pass -v domain17_disposable=yes for an isolated disposable cluster'; END $$;
\endif
select :'domain17_disposable' = 'yes' as confirmed \gset
\if :confirmed
\else
  DO $$ BEGIN RAISE EXCEPTION 'Refusing: domain17_disposable must equal yes'; END $$;
\endif
DO $$ BEGIN
 IF current_setting('server_version_num')::integer / 10000 <> 18 THEN
   RAISE EXCEPTION 'PostgreSQL 18 required';
 END IF;
 IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN
   RAISE EXCEPTION 'disposable superuser required';
 END IF;
 IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname IN ('base','domain_candidate','pool_candidate','pool_candidate_api'))
 OR EXISTS (SELECT 1 FROM pg_roles WHERE rolname IN ('pool_candidate_owner','pool_candidate_adapter','pool_candidate_reader','pool_candidate_writer')) THEN
   RAISE EXCEPTION 'candidate objects or roles already exist; use a fresh disposable cluster';
 END IF;
END $$;
\echo 'DOM-A: installing actual base and identity candidate'
\ir ../../ddl/base/0004_public_id.sql
\ir ../../candidates/domain/0011_identity.sql
\ir ../../candidates/domain/test_identity.sql
\ir identity_assert.sql
\echo 'PASS DOM-A candidate acceptance and exceptions'
\echo 'DOM-B: installing actual transactional pool candidate'
\ir ../../candidates/tenant/0014_pool.sql
\ir ../../candidates/tenant/test_pool.sql
\ir audit_isolation.sql
\echo 'PASS DOM-B candidate context, RLS and audit assertions'
\ir domain18.sql

\ir retention20.sql
