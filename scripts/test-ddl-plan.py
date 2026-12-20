#!/usr/bin/env python3
"""Offline checks for the DDL manifest and planner."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('ddl_plan', ROOT / 'scripts/ddl-plan.py')
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        def entry(path, depends=(), bootstrap=False):
            file = self.root / path; file.parent.mkdir(parents=True, exist_ok=True); file.write_text('-- fixture\n')
            return {'path': path, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'depends_on': list(depends), 'transaction': 'transactional', 'capabilities': ['postgresql-18'], **({'bootstrap': True} if bootstrap else {})}
        def pkg(pid, file, deps=()):
            return {'package_id': pid, 'version': '1', 'depends_on': list(deps), 'capabilities': ['postgresql-18'], 'files': [file]}
        self.manifest = {'manifest_version': 1, 'tracking_schema': 'base', 'packages': [pkg('base', entry('database/ddl/base/0001_install_tracking.sql', bootstrap=True)), pkg('one/shared', entry('database/ddl/one/shared/0001.sql'), ['base']), pkg('two/shared', entry('database/ddl/two/shared/0001.sql'), ['one/shared'])]}

    def run_plan(self): return mod.plan(self.manifest, self.root, ['two/shared'])
    def test_homonyms_deterministic(self):
        result = self.run_plan()
        self.assertEqual([p for p, _ in result], ['base', 'one/shared', 'two/shared'])
        self.assertEqual(result, self.run_plan())
    def test_missing_dependency_and_chain(self):
        self.manifest['packages'][2]['depends_on'] = ['missing']
        with self.assertRaisesRegex(ValueError, 'two/shared -> missing'): self.run_plan()
    def test_cycle_and_chain(self):
        self.manifest['packages'][1]['depends_on'] = ['two/shared']
        with self.assertRaisesRegex(ValueError, 'ciclo:.*one/shared.*two/shared.*one/shared'): self.run_plan()
    def test_duplicate_id(self):
        self.manifest['packages'].append(copy.deepcopy(self.manifest['packages'][1]))
        with self.assertRaisesRegex(ValueError, 'duplicado'): self.run_plan()
    def test_changed_checksum(self):
        (self.root / self.manifest['packages'][1]['files'][0]['path']).write_text('changed')
        with self.assertRaisesRegex(ValueError, 'checksum divergente'): self.run_plan()
    def test_schema_and_bootstrap(self):
        self.manifest['tracking_schema'] = 'other'
        with self.assertRaisesRegex(ValueError, 'schema'): self.run_plan()
        self.manifest['tracking_schema'] = 'base'; del self.manifest['packages'][0]['files'][0]['bootstrap']
        with self.assertRaisesRegex(ValueError, 'bootstrap'): self.run_plan()
    def test_missing_file_dependency(self):
        self.manifest['packages'][2]['files'][0]['depends_on'] = ['database/ddl/absent.sql']
        with self.assertRaisesRegex(ValueError, 'dependência desconhecida'): self.run_plan()
    def test_real_cli_without_psql(self):
        env = dict(os.environ, PATH='/nonexistent', DATABASE_URL='postgresql://invalid')
        cmd = [sys.executable, str(ROOT / 'scripts/ddl-plan.py'), '--package', 'prop4you/leadfinder_group']
        one = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
        two = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
        self.assertEqual(one.stdout, two.stdout)
        self.assertIn('base@', one.stdout); self.assertIn('prop4you/leadfinder_group@', one.stdout)
        self.assertNotIn('postgresql://', one.stdout + one.stderr)
        manifest = json.loads((ROOT / 'database/ddl/manifest.json').read_text())
        actual = {str(p.relative_to(ROOT)) for p in (ROOT / 'database/ddl').rglob('*.sql')}
        listed = {f['path'] for p in manifest['packages'] for f in p['files']}
        self.assertEqual(actual, listed)


if __name__ == '__main__': unittest.main()
