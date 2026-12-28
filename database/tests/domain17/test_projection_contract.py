"""Offline guards for DOM-D sources and existing proof coverage; not a SQL runner."""
import copy
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[3]
LFG = 'database/ddl/projects/prop4you/leadfinder_group/'
GATES = (
    'representative_corpus_observed', 'matrix_leadfinder_semantic_approval',
    'stable_or_intentionally_provider_specific',
    'query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need',
    'safe_cast_or_coercion_exists', 'durable_lineage_to_raw_json',
    'privacy_pii_classified',
)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def check_policy(policy):
    gates = policy['promotion_gates']
    if not isinstance(gates, list) or any(
        not isinstance(gate, dict)
        or type(gate.get('gate_key')) is not str
        or type(gate.get('gate_number')) is not int
        or type(gate.get('required')) is not bool
        for gate in gates
    ):
        raise ValueError('invalid gate types')
    expected = [dict(gate_key=key, gate_number=i, required=True)
                for i, key in enumerate(GATES, 1)]
    if gates != expected:
        raise ValueError('canonical seven required gates differ')


def require_fragments(source, fragments):
    # Textually filter simple line and non-nested block comments; not a SQL parser.
    source = re.sub(r'/\*.*?\*/', '', source, flags=re.DOTALL)
    source = '\n'.join(line.split('--', 1)[0] for line in source.splitlines())
    for fragment in fragments:
        if fragment not in source:
            raise ValueError('missing contract fragment: ' + fragment)


# These are explicit guards, not an attempt to interpret or prove SQL semantics.
SOURCES = {
    LFG + '0001_staging_candidates.sql': (
        'unique (source_publication_id)', 'on conflict (source_publication_id) do update',
        "p.publication_status in ('ready_for_review','published')"),
    LFG + '0002_materialization_runs.sql': (
        'unique (materialization_run_id, staging_candidate_id)',
        'staging_candidate_id uuid not null references'),
    LFG + '0003_operational_minimum.sql': (
        'unique (materialization_result_id)', 'on conflict (materialization_result_id) do update',
        "'lfg_group:' || replace(result_row.id::text"),
    LFG + '0006_projection_candidate_review_board.sql': (
        'unique (candidate_id, gate_key)', 'unique (candidate_id, gate_number)',
        "bool_and(e.gate_status = 'passed') filter (where e.required)",
        "r.review_status = 'approved' and r.all_required_gates_passed = true and a.all_required_gates_passed = true"),
    LFG + '0007_systemarea_autocomplete_geography_projection.sql': (
        'ST_SRID(centroid) = 4326', 'ST_SRID(bbox) = 4326', 'ST_SRID(boundary) = 4326',
        'ST_SetSRID(ST_MakePoint(p_center_lng, p_center_lat), 4326)',
        'search_system_area_autocomplete'),
    'database/ddl/base/0008_audit_log.sql': (
        'changes jsonb not null', 'metadata jsonb not null',
        "coalesce(p_changes, '{}'::jsonb)", 'audit_log_created_idx'),
    'database/candidates/projections/0008_seven_gate_status.sql': (
        'count(e.id) = 7', 'and (e.gate_number, e.gate_key) in ('),
    'database/candidates/projections/0009_system_area_bounds.sql': (
        "raise exception 'invalid bbox coordinates'", "raise exception 'bbox requires west/south/east/north'"),
    'database/candidates/projections/0010_audit_minimization.sql': (
        "(new.changes - 'kind') <> '{}'::jsonb", "(new.metadata - 'origin') <> '{}'::jsonb",
        'create trigger audit_minimal_payload_candidate'),
    'database/candidates/projections/0011_audit_retention_selection.sql': (
        'global_legal_hold boolean not null default true', 'where not p.global_legal_hold',
        'and p.approved_before <= current_timestamp', 'and l.created_at < p.approved_before',
        'order by l.created_at, l.id'),
    'database/tests/domain17/domain18.sql': (
        "raise exception 'seed replay counts'", "raise exception 'historical six-gate observation changed'",
        "raise exception 'six approved'", "raise exception 'seven denied'",
        "raise exception 'unknown approved'", "raise exception 'blocked approved'",
        "changes->>'field'='synthetic-private-value'", "raise exception 'historical row changed'",
        "raise exception 'rejected audit write persisted'", "raise exception 'business write survived audit failure'",
        'set enable_seqscan=off', 'explain (format json, costs off)',
        'projection_candidate_gate_evaluations_candidate_idx'),
    'database/tests/domain17/geo18.sql': (
        "raise exception 'spatial identity, SRID or first valid geometry'", "raise exception 'duplicate alias'",
        "raise exception 'wrong SRID accepted'", "raise exception 'bbox bounds observation changed'",
        "raise exception 'invalid bbox accepted'", "raise exception 'invalid bbox changed data'",
        'set enable_seqscan=off', 'system_areas_centroid_gist_idx'),
    'database/tests/domain17/retention20.sql': (
        "raise exception 'missing policy must deny'", "raise exception 'global hold must deny'",
        "raise exception 'selection or hold failed: %'", "raise exception 'limit or ordering failed'",
        "raise exception 'selection changed rows'", "raise exception 'future cutoff must deny'",
        "raise exception 'retention fixture rollback failed'"),
}


class ProjectionContractTests(unittest.TestCase):
    def test_canonical_policy_and_negative_cases(self):
        path = ROOT / 'docs/schemas/prop4you/lfg/projection-policy.v1.json'
        policy = json.loads(path.read_text(), object_pairs_hook=unique_object)
        check_policy(policy)
        mutations = []
        for field, value in (('gate_key', 'unknown'), ('gate_key', None),
                             ('required', False), ('required', 1),
                             ('gate_number', True), ('gate_number', 1.0)):
            mutated = copy.deepcopy(policy)
            mutated['promotion_gates'][0][field] = value
            mutations.append(mutated)
        missing = copy.deepcopy(policy)
        missing['promotion_gates'].pop()
        mutations.append(missing)
        duplicate = copy.deepcopy(policy)
        duplicate['promotion_gates'][1] = duplicate['promotion_gates'][0]
        mutations.append(duplicate)
        for mutated in mutations:
            with self.subTest(mutated=mutated), self.assertRaises(ValueError):
                check_policy(mutated)
        with self.assertRaises(ValueError):
            json.loads('{"gate": 1, "gate": 2}', object_pairs_hook=unique_object)

    def test_source_and_proof_guards_and_removal_mutations(self):
        for path, fragments in SOURCES.items():
            source = (ROOT / path).read_text()
            with self.subTest(path=path):
                require_fragments(source, fragments)
                for fragment in fragments:
                    with self.subTest(removed=fragment), self.assertRaises(ValueError):
                        require_fragments(source.replace(fragment, ''), fragments)
                    with self.subTest(commented=fragment), self.assertRaises(ValueError):
                        require_fragments(source.replace(fragment, '') + '\n-- ' + fragment, fragments)


if __name__ == '__main__':
    unittest.main()
