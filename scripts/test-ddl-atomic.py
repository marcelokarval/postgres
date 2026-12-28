#!/usr/bin/env python3
"""T0 only: isolated doubles, no database driver or server."""
import importlib.util
import json
import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('atomic', ROOT / 'scripts/ddl-atomic.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

class Result:
    def __init__(self, row): self.row = row
    def fetchone(self): return self.row
    def fetchall(self): return self.row

class Double:
    def __init__(self, fail_sql=None, lock=True):
        self.log = []; self.committed = []; self.staged = None
        self.fail_sql = fail_sql; self.lock = lock
    @contextmanager
    def transaction(self):
        self.staged = []
        try:
            yield
        except Exception:
            self.log.append('rollback'); self.staged = None; raise
        else:
            self.committed.extend(self.staged); self.log.append('commit'); self.staged = None
    def execute(self, sql, args=None, **kw):
        self.log.append(sql)
        if 'pg_try_advisory_lock' in sql: return Result((self.lock,))
        if 'pg_advisory_unlock' in sql: return Result((True,))
        if 'INSERT INTO base.ddl_migrations' in sql and self.fail_sql == 'legacy conflict':
            return Result(None)
        if 'INSERT INTO base.ddl_migrations' in sql:
            if self.staged is not None: self.staged.append((sql, args))
            return Result((args[2],))
        if self.fail_sql and self.fail_sql in sql:
            self.fail_sql = None
            raise RuntimeError('injected')
        if self.staged is not None: self.staged.append((sql, args))
        return Result([])

class AtomicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / 'database/ddl/manifest.json').read_text())
        cls.all, cls.selected, cls.content = a.prepare(cls.manifest, ['base'], 'base')
    def test_offline_without_driver(self):
        p = subprocess.run([sys.executable, '-S', str(ROOT / 'scripts/ddl-atomic.py'), '--dry-run', '--package', 'base'], text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(p.stdout.splitlines()), 10)
    def test_incompatible_schema(self):
        with self.assertRaises(ValueError): a.prepare(self.manifest, ['base'], 'other')
    def test_timeout_does_not_mutate(self):
        db = Double(lock=False)
        with self.assertRaises(TimeoutError): a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content, 0)
        self.assertEqual(db.committed, [])
    def test_read_error_propagates_before_mutation(self):
        db = Double(fail_sql='to_regnamespace')
        with self.assertRaises(RuntimeError): a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertEqual(db.committed, [])
        self.assertTrue(any('pg_advisory_unlock' in s for s in db.log))
    def test_bootstrap_and_each_success_together(self):
        db = Double()
        with patch.object(a, 'read_state', return_value=(False, False, {}, {}, {}, [])):
            a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertEqual(sum('INSERT INTO base.ddl_atomic_applied' in sql for sql, _ in db.committed), 10)
        self.assertEqual(db.log.count('commit'), 10)
        self.assertEqual(sum('INSERT INTO base.ddl_migrations' in sql for sql, _ in db.committed), 10)
        self.assertTrue(any(self.content[a.BOOT] == sql for sql, _ in db.committed))
    def test_ledger_failure_rolls_back_effect_and_records_attempt(self):
        first = self.selected[1][1]['path']
        db = Double(fail_sql='INSERT INTO base.ddl_atomic_applied')
        with patch.object(a, 'read_state', return_value=(True, True, {}, {a.BOOT: 'base'}, {a.BOOT: 'base'}, [])):
            with self.assertRaises(RuntimeError): a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertNotIn(self.content[first], [s for s, _ in db.committed])
        self.assertTrue(any('INSERT INTO base.ddl_atomic_attempts' in s for s, _ in db.committed))
        self.assertIn('rollback', db.log)
    def test_legacy_conflict_rolls_back_effect(self):
        first = self.selected[1][1]['path']
        db = Double(fail_sql='legacy conflict')
        with patch.object(a, 'read_state', return_value=(True, True, {}, {a.BOOT: 'base'}, {a.BOOT: 'base'}, [])):
            with self.assertRaises(ValueError): a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertNotIn(self.content[first], [s for s, _ in db.committed])
        self.assertTrue(any('INSERT INTO base.ddl_atomic_attempts' in s for s, _ in db.committed))

    def test_reapply_skips_all(self):
        mapped = {e['path']: pid for pid, e in self.selected}
        db = Double()
        with patch.object(a, 'read_state', return_value=(True, True, {}, mapped, mapped, [])):
            a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertFalse(any(s in self.content.values() for s in db.log))
    def test_legacy_bootstrap_adopted_without_execution(self):
        entry = self.selected[0][1]
        row = {'package_name': 'base', 'filename': '0001_install_tracking.sql', 'checksum': entry['sha256'], 'status': 'applied'}
        _, mapped, attempts = a.history.validate(self.manifest, ROOT, ['base'], 'base', {'ledger_version': 0, 'tracking_schema': 'base', 'rows': [row]})
        self.assertEqual(mapped, {a.BOOT: 'base'})
        db = Double()
        with patch.object(a, 'read_state', return_value=(True, False, mapped, {}, mapped, attempts)):
            a.install(db, self.manifest, ['base'], 'base', self.all, self.selected, self.content)
        self.assertNotIn(self.content[a.BOOT], db.log)
        self.assertEqual(sum('INSERT INTO base.ddl_atomic_applied' in sql for sql, _ in db.committed), 10)
    def test_historical_drift_rejected(self):
        row = {'package_name': 'base', 'filename': '0001_install_tracking.sql', 'checksum': '0' * 64, 'status': 'applied'}
        with self.assertRaises(ValueError):
            a.history.validate(self.manifest, ROOT, ['base'], 'base', {'ledger_version': 0, 'tracking_schema': 'base', 'rows': [row]})

    def test_ambiguous_legacy_rejected(self):
        history = {'ledger_version': 0, 'tracking_schema': 'base', 'rows': [{'package_name': 'unknown', 'filename': '0001.sql', 'checksum': '0' * 64, 'status': 'applied'}]}
        with self.assertRaises(ValueError): a.history.validate(self.manifest, ROOT, ['base'], 'base', history)

if __name__ == '__main__': unittest.main()
