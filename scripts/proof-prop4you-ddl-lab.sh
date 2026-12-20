#!/usr/bin/env bash
set -euo pipefail

# Prop4You DDL lab proof.
# Applies base DDL + current experimental Prop4You provider/sourcehub/matrix/leadfinder package into a clean lab DB.
# Does not call providers and does not create raw/fake/redacted payload fixtures.

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ "${1:-}" != "--reset" || $# != 1 || ! "${LAB_ID:-}" =~ ^[a-f0-9]{16}$ ]]; then
  echo "Usage: LAB_ID=<16 lowercase hex> PGUSER=<owner> PGPASSWORD=<password> $0 --reset" >&2
  exit 2
fi
: "${PGUSER:?PGUSER required}" "${PGPASSWORD:?PGPASSWORD required}"
LAB_DB="pg18_lab_prop4you_$LAB_ID"
for var in ${!PG@}; do
  case "$var" in PGUSER|PGPASSWORD) ;; *) unset "$var" ;; esac
done
unset DATABASE_URL
export PGHOST=127.0.0.1 PGPORT=54318 PGUSER PGPASSWORD PGDATABASE="$LAB_DB"
REPORT_PATH="$PROJECT_ROOT/docs/reports/ddl-labs/prop4you-$LAB_ID/prop4you-sourcehub-matrix-ddl-lab-proof.md"
KEEP_DB="${KEEP_DB:-0}"
[[ "$KEEP_DB" == 0 || "$KEEP_DB" == 1 ]] || { echo 'invalid KEEP_DB' >&2; exit 2; }
# The planner validates hashes and resolves dependencies before any mutation.
PLAN="$(python3 "$PROJECT_ROOT/scripts/ddl-plan.py" --package prop4you/providers --package prop4you/sourcehub --package prop4you/matrix --package prop4you/leadfinder --package prop4you/leadfinder_group)"
mapfile -t apply_files < <(printf '%s\n' "$PLAN" | awk '{print $2}')
python3 "$PROJECT_ROOT/scripts/ddl-lab-guard.py" --kind prop4you --id "$LAB_ID" --action reset --reset
psql_lab=(psql -X -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$LAB_DB" -v ON_ERROR_STOP=1 -q)
for f in "${apply_files[@]}"; do
  echo "applying $f"
  "${psql_lab[@]}" -f "$PROJECT_ROOT/$f"
done

validation_sql=$(cat <<'SQL'
with expected_schemas(schema_name) as (
  values ('prop4you_provider'), ('prop4you_sourcehub'), ('prop4you_matrix'), ('prop4you_leadfinder')
), expected_tables(schema_name, table_name) as (
  values
    ('prop4you_provider','providers'),
    ('prop4you_provider','payload_classes'),
    ('prop4you_provider','provider_payload_classes'),
    ('prop4you_sourcehub','raw_records'),
    ('prop4you_sourcehub','corpus_samples'),
    ('prop4you_sourcehub','source_lineage_edges'),
    ('prop4you_sourcehub','enrichment_requests'),
    ('prop4you_sourcehub','translated_dto_publications'),
    ('prop4you_matrix','canonical_families'),
    ('prop4you_matrix','canonical_fields'),
    ('prop4you_matrix','mapping_versions'),
    ('prop4you_matrix','provider_path_mappings'),
    ('prop4you_matrix','mapping_reviews'),
    ('prop4you_matrix','mapping_sessions'),
    ('prop4you_matrix','transformation_artifacts'),
    ('prop4you_matrix','artifact_field_mappings'),
    ('prop4you_matrix','raw_path_extraction_runs'),
    ('prop4you_matrix','raw_path_summary_evidence'),
    ('prop4you_leadfinder','canonical_dictionary_versions'),
    ('prop4you_leadfinder','canonical_families'),
    ('prop4you_leadfinder','canonical_fields'),
    ('prop4you_leadfinder','canonical_gaps'),
    ('prop4you_leadfinder','growth_pressure_signals'),
    ('prop4you_leadfinder','raw_evidence_gap_bridges'),
    ('prop4you_leadfinder','dictionary_promotion_preparations')
), missing_schemas as (
  select schema_name from expected_schemas e
  where not exists (select 1 from information_schema.schemata s where s.schema_name=e.schema_name)
), missing_tables as (
  select schema_name || '.' || table_name as table_name from expected_tables e
  where not exists (
    select 1 from information_schema.tables t
    where t.table_schema=e.schema_name and t.table_name=e.table_name
  )
), uncommented_tables as (
  select e.schema_name || '.' || e.table_name as table_name
  from expected_tables e
  join pg_class c on c.relname=e.table_name
  join pg_namespace n on n.oid=c.relnamespace and n.nspname=e.schema_name
  where obj_description(c.oid, 'pg_class') is null
), counts as (
  select
    (select count(*) from prop4you_provider.providers) as provider_count,
    (select count(*) from prop4you_provider.payload_classes) as payload_class_count,
    (select count(*) from information_schema.tables where table_schema='prop4you_sourcehub' and table_name='translated_dto_publications') as sourcehub_translated_dto_table_count,
    (select count(*) from information_schema.views where table_schema='prop4you_sourcehub' and table_name='v_translated_dto_publication_review') as sourcehub_translated_dto_view_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_sourcehub' and routine_name in ('publish_translated_dtos_from_field_mapping_set','validate_translated_dto_publication')) as sourcehub_translated_dto_function_count,
    (select count(*) from prop4you_matrix.canonical_families) as matrix_mirror_family_count,
    (select count(*) from prop4you_matrix.mapping_versions) as mapping_version_count,
    (select count(*) from information_schema.tables where table_schema='prop4you_matrix' and table_name in ('mapping_sessions','transformation_artifacts','artifact_field_mappings')) as matrix_artifact_table_count,
    (select count(*) from information_schema.tables where table_schema='prop4you_matrix' and table_name in ('raw_path_extraction_runs','raw_path_summary_evidence')) as matrix_raw_path_table_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_matrix' and routine_name in ('jsonb_path_label','refresh_raw_path_summary_evidence','raw_record_path_type_evidence')) as matrix_raw_path_function_count,
    (select count(*) from information_schema.views where table_schema='prop4you_matrix' and table_name in ('v_raw_record_leaf_path_evidence','v_raw_path_current_summary','v_quality_report_artifacts','v_field_mapping_set_artifacts')) as matrix_raw_path_view_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_matrix' and routine_name='create_raw_path_quality_report_artifact') as matrix_quality_report_function_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_matrix' and routine_name='create_field_mapping_set_from_gap_bridges') as matrix_field_mapping_function_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_leadfinder' and routine_name in ('propose_raw_evidence_gap_bridge','bridge_raw_evidence_gap_candidates')) as leadfinder_gap_bridge_function_count,
    (select count(*) from information_schema.tables where table_schema='prop4you_leadfinder' and table_name='raw_evidence_gap_bridges') as leadfinder_gap_bridge_table_count,
    (select count(*) from information_schema.routines where routine_schema='prop4you_leadfinder' and routine_name='prepare_dictionary_promotions_from_field_mapping_set') as leadfinder_promotion_prepare_function_count,
    (select count(*) from information_schema.tables where table_schema='prop4you_leadfinder' and table_name='dictionary_promotion_preparations') as leadfinder_promotion_prepare_table_count,
    (select count(*) from prop4you_leadfinder.canonical_dictionary_versions) as leadfinder_dictionary_version_count,
    (select count(*) from prop4you_leadfinder.canonical_families) as leadfinder_family_count,
    (select count(*) from prop4you_leadfinder.canonical_fields) as leadfinder_field_count
)
select jsonb_build_object(
  'missing_schemas', coalesce((select jsonb_agg(schema_name) from missing_schemas), '[]'::jsonb),
  'missing_tables', coalesce((select jsonb_agg(table_name) from missing_tables), '[]'::jsonb),
  'uncommented_tables', coalesce((select jsonb_agg(table_name) from uncommented_tables), '[]'::jsonb),
  'counts', (select to_jsonb(counts) from counts),
  'jsonb_path_type_smoke', prop4you_provider.jsonb_path_type('{"data":{"result":{"beds":3}}}'::jsonb, array['data','result','beds']),
  'jsonb_leaf_paths_smoke_count', (select count(*) from prop4you_provider.jsonb_leaf_paths('{"data":{"result":{"beds":3,"tags":["a"]}}}'::jsonb, 6))
)::text;
SQL
)
validation_json="$("${psql_lab[@]}" -Atc "$validation_sql")"

VALIDATION_JSON="$validation_json" python3 - <<'PY'
import json, os, sys
payload = json.loads(os.environ['VALIDATION_JSON'])
errors = []
for key in ['missing_schemas', 'missing_tables', 'uncommented_tables']:
    if payload.get(key) != []:
        errors.append(f'{key}={payload.get(key)!r}')
if payload.get('jsonb_path_type_smoke') != 'number':
    errors.append(f"jsonb_path_type_smoke={payload.get('jsonb_path_type_smoke')!r}")
if int(payload.get('jsonb_leaf_paths_smoke_count') or 0) < 2:
    errors.append(f"jsonb_leaf_paths_smoke_count={payload.get('jsonb_leaf_paths_smoke_count')!r}")
counts = payload.get('counts') or {}
for key in ['provider_count', 'payload_class_count', 'sourcehub_translated_dto_table_count', 'sourcehub_translated_dto_view_count', 'sourcehub_translated_dto_function_count', 'matrix_mirror_family_count', 'mapping_version_count', 'matrix_artifact_table_count', 'matrix_raw_path_table_count', 'matrix_raw_path_function_count', 'matrix_raw_path_view_count', 'matrix_quality_report_function_count', 'matrix_field_mapping_function_count', 'leadfinder_gap_bridge_function_count', 'leadfinder_gap_bridge_table_count', 'leadfinder_promotion_prepare_function_count', 'leadfinder_promotion_prepare_table_count', 'leadfinder_dictionary_version_count', 'leadfinder_family_count', 'leadfinder_field_count']:
    if int(counts.get(key) or 0) <= 0:
        errors.append(f'{key}={counts.get(key)!r}')
if errors:
    print('validation_failed: ' + '; '.join(errors), file=sys.stderr)
    sys.exit(1)
PY

mkdir -p "$(dirname "$REPORT_PATH")"
cat > "$REPORT_PATH" <<REPORT
# Prop4You Provider + SourceHub + Matrix + LeadFinder DDL Lab Proof

Status: PASS
LAB_DB: $LAB_DB
PGHOST: $PGHOST
PGPORT: $PGPORT

## Scope

Applied base DDL and experimental Prop4You provider/sourcehub/matrix/leadfinder DDL into a clean lab DB.

No provider calls were made.
No raw/fake/redacted fixtures were created.

## Apply order

$(printf -- '- `%s`\n' "${apply_files[@]#$PROJECT_ROOT/}")

## Validation JSON

\`\`\`json
$validation_json
\`\`\`

## Boundary

This proves DDL apply/comment/object smoke for experimental Provider + SourceHub + Matrix mirror/candidate + LeadFinder dictionary gate.
It does not prove final Prop4You property/owner tables, provider runtime calls, production deployment, real raw ingestion, or LeadFinder materialization.
REPORT

if [[ "$KEEP_DB" != "1" ]]; then
  python3 "$PROJECT_ROOT/scripts/ddl-lab-guard.py" --kind prop4you --id "$LAB_ID" --action cleanup --reset
fi

echo "prop4you_ddl_lab_proof_ok"
echo "$REPORT_PATH"
