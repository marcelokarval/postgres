#!/usr/bin/env python3
"""T0 offline source guards; these do not execute SQL or prove DOM-D."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'database/ddl/projects/prop4you'

# Each anchor is an actual constraint, reference or guard, not a comment.
CHECKS = {
    'providers/0001_provider_registry.sql': [
        r'unique\s*\(provider_key\)', r'unique\s*\(provider_id,\s*payload_class_id\)'],
    'sourcehub/0002_translated_dto_publications.sql': [
        r'references\s+prop4you_sourcehub\.raw_records\(id\)',
        r'references\s+prop4you_matrix\.transformation_artifacts\(id\)',
        r'references\s+prop4you_leadfinder\.canonical_dictionary_versions\(id\)',
        r"artifact_row\.artifact_kind\s*<>\s*'field_mapping_set'",
        r'artifact_row\.dictionary_version_id\s*<>\s*new\.leadfinder_dictionary_version_id',
        r"publication_status\s*<>\s*'published'\s+or\s+publication_gate_status\s*=\s*'passed'"],
    'matrix/0002_mapping_sessions.sql': [
        r'references\s+prop4you_leadfinder\.canonical_dictionary_versions\(id\)',
        r'create table if not exists prop4you_matrix\.transformation_artifacts'],
    'leadfinder/0004_dictionary_promotion_review_apply.sql': [
        r"review_row\.review_status\s*<>\s*'accepted'\s+or\s+review_row\.review_decision\s*<>\s*'accept'",
        r'create or replace function prop4you_leadfinder\.apply_dictionary_promotion_review'],
    'leadfinder_group/0001_staging_candidates.sql': [
        r'references\s+prop4you_sourcehub\.translated_dto_publications\(id\)',
        r'unique\s*\(source_publication_id\)', r'on conflict\s*\(source_publication_id\)'],
    'leadfinder_group/0002_materialization_runs.sql': [
        r'unique\s*\(materialization_run_id,\s*staging_candidate_id\)'],
    'leadfinder_group/0003_operational_minimum.sql': [
        r'unique\s*\(materialization_result_id\)', r'on conflict\s*\(materialization_result_id\)'],
}


def sql_without_comments(text):
    return re.sub(r'/\*.*?\*/|--[^\n]*', '', text, flags=re.S)


def missing(text, patterns):
    sql = sql_without_comments(text)
    return [p for p in patterns if not re.search(p, sql, re.I)]


def functional_acceptance(status):
    """Conservative classification: only explicit accepted status qualifies."""
    return status.strip().lower() == 'accepted'


class ProjectionSources(unittest.TestCase):
    def test_sql_anchors_and_missing_anchor_is_detected(self):
        for path, patterns in CHECKS.items():
            text = (ROOT / path).read_text(encoding='utf-8')
            with self.subTest(path=path):
                self.assertEqual(missing(text, patterns), [])
            for pattern in patterns:
                with self.subTest(path=path, removed=pattern):
                    mutated = re.sub(pattern, '__removed__', text, flags=re.I)
                    self.assertIn(pattern, missing(mutated, [pattern]))

    def test_skeletons_cannot_receive_functional_acceptance(self):
        for module in ('reiq', 'skiptrace', 'realtor', 'internal', 'identity',
                       'geography', 'property', 'owner', 'user_workspace'):
            text = (ROOT / module / 'README.md').read_text(encoding='utf-8')
            status = re.search(r'^Status:\s*(.+)$', text, re.M).group(1)
            with self.subTest(module=module):
                self.assertRegex(status.lower(), r'(skeleton|boundary-only).*/ non-final')
                self.assertFalse(functional_acceptance(status))
        self.assertFalse(functional_acceptance('experimental / non-final'))
        self.assertTrue(functional_acceptance('accepted'))


if __name__ == '__main__':
    unittest.main()
