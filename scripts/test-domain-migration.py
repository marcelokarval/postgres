#!/usr/bin/env python3
"""T0 structural checks only; execute the SQL suite for behavioral evidence."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / 'database/candidates/domain/0011_identity.sql'
SQL_TEST = ROOT / 'database/candidates/domain/test_identity.sql'


class CandidateContract(unittest.TestCase):
    def test_migration_keeps_opt_in_boundary(self):
        sql = MIGRATION.read_text().lower()
        self.assertIn('not registered in the installer', sql)
        self.assertIn('create schema if not exists domain_candidate', sql)
        self.assertNotRegex(sql, r'\b(drop\s+(schema|table)|truncate)\b')
        self.assertIn('before update or delete on base.public_id_prefix_registry', sql)
        self.assertIn('immutable_prefix', sql)
        self.assertIn('inactive_prefix', sql)
        self.assertIn("'domain_candidate'::name, 'entity'::name, 'id'::name", sql)
        self.assertIn("substring(p_id::text from 15 for 1) <> '7'", sql)
        self.assertIn("substring(p_id::text from 20 for 1) not in", sql)

    def test_mutation_shape(self):
        sql = MIGRATION.read_text().lower()
        for fragment in ('for update', 'version_conflict', 'version = version + 1',
                         'identity_required', 'restore_conflict', 'invalid_transition',
                         'transaction_timestamp()', 'prior_state', 'jsonb_build_object(', 'for share',
                         'where not deleted'):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, sql)
        self.assertEqual(len(re.findall(r'version\s*=\s*version\s*\+\s*1', sql)), 1)

    def test_sql_fixture_has_rollback_and_cases(self):
        sql = SQL_TEST.read_text().lower()
        self.assertRegex(sql, r'\bbegin\s*;')
        self.assertRegex(sql, r'\brollback\s*;\s*$')
        for fragment in ('legacy reference lost', 'invalid_reference', 'inactive_prefix',
                         'expected invalid_reference for relation', 'expected invalid_reference for column',
                         'immutable_prefix', 'identity_required', 'version_conflict',
                         'rollback failed', 'restore_conflict', 'invalid_transition',
                         'missing prestate', 'audit leaked content', 'inactive interval lost', 'no-op incremented'):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, sql)


if __name__ == '__main__':
    unittest.main()
