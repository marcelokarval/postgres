#!/usr/bin/env python3
"""Offline guard tests: psql is always a recording double."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / 'scripts/ddl-lab-guard.py'
LAB_ID = '0123456789abcdef'


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        fake = self.dir / 'psql'
        fake.write_text('#!/bin/sh\ncat > "$TEST_SQL"\nprintf "%s\\n" "$@" > "$TEST_ARGS"\nexit "${TEST_RESULT:-0}"\n')
        fake.chmod(0o755)
        # The guard intentionally drops TEST_* variables, so record through fixed paths.
        fake.write_text(f'#!/bin/sh\ncat > "{self.dir}/sql"\nprintf "%s\\n" "$@" > "{self.dir}/args"\nexit 0\n')
        self.env = {'PATH': str(self.dir) + ':' + os.environ['PATH'], 'PGHOST': '127.0.0.1', 'PGPORT': '54318', 'PGUSER': 'labowner', 'PGPASSWORD': 'test', 'PGHOSTADDR': '203.0.113.1', 'PGSERVICE': 'unsafe'}

    def call(self, *args):
        return subprocess.run(['python3', str(GUARD), *args], env=self.env, capture_output=True, text=True)

    def test_reset_requires_explicit_consent_and_valid_id(self):
        for args in [('--kind','base','--id',LAB_ID,'--action','reset'), ('--kind','base','--id','postgres','--action','reset','--reset')]:
            self.assertNotEqual(self.call(*args).returncode, 0)
            self.assertFalse((self.dir / 'sql').exists())

    def test_refuses_remote_and_missing_owner(self):
        self.env['PGHOST'] = 'example.com'
        self.assertNotEqual(self.call('--kind','base','--id',LAB_ID,'--action','reset','--reset').returncode, 0)
        self.env['PGHOST'] = '127.0.0.1'
        del self.env['PGUSER']
        self.assertNotEqual(self.call('--kind','base','--id',LAB_ID,'--action','reset','--reset').returncode, 0)
        self.assertFalse((self.dir / 'sql').exists())

    def test_reset_contains_independent_guards_before_drop(self):
        self.assertEqual(self.call('--kind','base','--id',LAB_ID,'--action','reset','--reset').returncode, 0)
        sql = (self.dir / 'sql').read_text()
        self.assertLess(sql.index('RAISE EXCEPTION'), sql.index('DROP DATABASE'))
        for item in ('ddl-lab:base:' + LAB_ID + ':guard', 'ddl-lab:base:' + LAB_ID + ':target', 'pg_get_userbyid(datdba) = current_user', 'IS DISTINCT FROM', 'CREATE DATABASE'):
            self.assertIn(item, sql)
        self.assertNotIn('pg_terminate_backend', sql)
        self.assertIn('pg18_guard_base_' + LAB_ID, (self.dir / 'args').read_text())

    def test_cleanup_uses_same_checks_without_create(self):
        self.assertEqual(self.call('--kind','prop4you','--id',LAB_ID,'--action','cleanup','--reset').returncode, 0)
        sql = (self.dir / 'sql').read_text()
        self.assertIn('ddl-lab:prop4you:' + LAB_ID + ':target', sql)
        self.assertIn('ddl-lab:prop4you:' + LAB_ID + ':guard', sql)
        self.assertNotIn('CREATE DATABASE', sql)

    def test_proof_scripts_reject_without_reset_before_psql(self):
        for name in ('proof-ddl-base-lab.sh', 'proof-prop4you-ddl-lab.sh'):
            result = subprocess.run([str(ROOT / 'scripts' / name)], env=self.env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.dir / 'sql').exists())


if __name__ == '__main__':
    unittest.main()
