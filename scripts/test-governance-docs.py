#!/usr/bin/env python3
"""T0 regression scenarios for the existing governance gates.

Each ID is emitted only after its actual fixture assertion passes. These checks
exercise document and reservation behavior; they do not approve a task.
"""
import runpy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
platform = runpy.run_path(str(ROOT / 'scripts/test-platform-docs.py'))
inventory = runpy.run_path(str(ROOT / 'scripts/test-platform-inventory.py'))
coverage = runpy.run_path(str(ROOT / 'scripts/test-spec-coverage.py'))
progress = runpy.run_path(str(ROOT / 'scripts/test-progress.py'))
governance = runpy.run_path(str(ROOT / 'scripts/governance-docs.py'))


class Scenarios(unittest.TestCase):
    def run_fixture(self, cls, method):
        result = unittest.TestResult()
        cls(method).run(result)
        self.assertEqual(result.testsRun, 1)
        self.assertFalse(result.errors or result.failures, result.errors + result.failures)
        self.assertFalse(result.skipped)

    def test_BR_ADR_OK(self):
        first = (ROOT / 'docs/governance/adrs/0001-instancia-federacao.md').read_text()
        second = (ROOT / 'docs/governance/adrs/0002-autoridade-sql-http.md').read_text()
        for token in ('uma instância', 'FDW', 'métrica', 'aprovação posterior'):
            self.assertIn(token, first)
        for token in ('PostgreSQL', 'OpenAPI', 'autoridade'):
            self.assertIn(token, second)
        self.assertEqual(governance['topology']('module'), 'current-phase')

    def test_BR_ADR_EX(self):
        for kind in ('fdw', 'second-cluster'):
            for evidence in ({}, {'adr': 'ADR-NEW', 'metric': 'latency'}):
                self.assertTrue(governance['topology'](kind, **evidence).startswith('BLOCKED'))
            self.assertTrue(governance['topology'](kind, 'ADR-NEW', 'latency', 'decision').startswith('review-required'))

    def test_BR_GUIDE_OK(self):
        result = subprocess.run([sys.executable, 'scripts/test-onboarding.py', '--internal'], cwd=ROOT,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        governance['guide_commands'](ROOT)

    def test_BR_GUIDE_EX(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / 'docs/platform/agents/broken.md'
            page.parent.mkdir(parents=True)
            page.write_text('Pré-requisito ausente\n```bash\nnonexistent_pg18_command_987\n```\n')
            with self.assertRaisesRegex(ValueError, 'unavailable command'):
                governance['guide_commands'](root)
            page.write_text('```bash\npython3 scripts/missing.py\n```\n')
            with self.assertRaisesRegex(ValueError, 'missing script'):
                governance['guide_commands'](root)

    def test_BR_NAMING_OK(self):
        old = b'-- applied'
        proposed = {'0001_initial.sql': old, '0002_add_table.sql': b'-- new'}
        governance['migrations'](proposed, {'0001': '0001_initial.sql'},
                                  {'0001_initial.sql': hashlib.sha256(old).hexdigest()})

    def test_BR_NAMING_EX(self):
        check = governance['migrations']
        with self.assertRaisesRegex(ValueError, 'reserved'):
            check({'0002_new.sql': b'x'}, {'0002': '0002_other.sql'}, {})
        with self.assertRaisesRegex(ValueError, 'reserved'):
            check({'0002_new.sql': b'x', '0002_other.sql': b'y'}, {}, {})
        with self.assertRaisesRegex(ValueError, 'invalid migration'):
            check({'2_Bad.sql': b'x'}, {}, {})
        with self.assertRaisesRegex(ValueError, 'applied'):
            check({'0002_renamed.sql': b'x'}, {}, {'0001_old.sql': hashlib.sha256(b'x').hexdigest()})
        with self.assertRaisesRegex(ValueError, 'applied'):
            check({'0001_old.sql': b'changed'}, {}, {'0001_old.sql': hashlib.sha256(b'x').hexdigest()})

    def test_BR_MAP_OK(self):
        self.run_fixture(platform['DocumentTests'], 'test_all_entries_and_links')

    def test_BR_MAP_EX(self):
        self.run_fixture(platform['DocumentTests'], 'test_missing_source')
        self.run_fixture(platform['DocumentTests'], 'test_missing_evidence')

    def test_BR_BASELINE_OK(self):
        self.run_fixture(inventory['InventoryTest'], 'test_without_runner_is_deterministic_and_blocked')
        self.run_fixture(inventory['InventoryTest'], 'test_runner_categories_are_distinct_and_deterministic')

    def test_BR_BASELINE_EX(self):
        self.run_fixture(inventory['InventoryTest'], 'test_mismatch_and_bad_data_do_not_promote_or_leak')

    def test_BR_TRACE_OK(self):
        self.run_fixture(coverage['CoverageTests'], 'test_baseline')

    def test_BR_TRACE_EX(self):
        self.run_fixture(coverage['CoverageTests'], 'test_orphan')
        self.run_fixture(coverage['CoverageTests'], 'test_semantic_text_drift')

    def reservation(self, registry, owner, path):
        return subprocess.run([sys.executable, str(ROOT / 'scripts/onboarding-reservations.py'),
                               '--registry', str(registry), 'reserve', '--owner', owner, path],
                              capture_output=True, text=True)

    def test_BR_READY_OK(self):
        self.run_fixture(progress['ProgressTests'], 'test_initial')
        with tempfile.TemporaryDirectory() as tmp:
            result = self.reservation(Path(tmp) / 'reservas.json', 'a', 'docs/example.md')
            self.assertEqual(result.returncode, 0, result.stderr)
            task = dict(scope='migration', owner='a', criteria='review', proof='T0', state='READY', dependencies=[dict(id='prior', state='DONE')], files=['docs/example.md'])
            governance['readiness'](task, json.loads((Path(tmp) / 'reservas.json').read_text()))

    def test_BR_READY_EX(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = Path(tmp) / 'reservas.json'
            self.assertEqual(self.reservation(registry, 'a', 'docs/example').returncode, 0)
            conflict = self.reservation(registry, 'b', 'docs/example/item.md')
            self.assertNotEqual(conflict.returncode, 0)
            self.assertIn('AGUARDANDO', conflict.stderr)
            task = dict(scope='migration', owner='b', criteria='review', proof='T0', state='READY', dependencies=[dict(id='prior', state='DONE')], files=['docs/example/item.md'])
            with self.assertRaises(ValueError):
                governance['readiness'](task, json.loads(registry.read_text()))
            for field in ('scope', 'owner', 'criteria', 'proof', 'files'):
                broken = dict(task, **{field: None})
                with self.subTest(field=field), self.assertRaises(ValueError):
                    governance['readiness'](broken, {})

    def test_BR_DOCSYNC_OK(self):
        self.run_fixture(platform['DocumentTests'], 'test_all_entries_and_links')
        self.run_fixture(platform['DocumentTests'], 'test_documentation_impact')

    def test_BR_DOCSYNC_EX(self):
        self.run_fixture(platform['DocumentTests'], 'test_stale_entry')
        self.run_fixture(platform['DocumentTests'], 'test_documentation_impact')


if __name__ == '__main__':
    class ScenarioResult(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            print(test._testMethodName.removeprefix('test_').replace('_', '-') + ': PASS T0', flush=True)

    unittest.main(testRunner=unittest.TextTestRunner(verbosity=2, resultclass=ScenarioResult))
