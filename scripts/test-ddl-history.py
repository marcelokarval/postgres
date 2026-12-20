#!/usr/bin/env python3
"""T0 tests for the offline legacy ledger planner."""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('ddl_history', ROOT / 'scripts/ddl-history.py')
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / 'database/ddl/manifest.json').read_text())
        self.base = next(p for p in self.manifest['packages'] if p['package_id'] == 'base')
        self.rows = [{'package_name': 'base', 'filename': Path(e['path']).name, 'checksum': e['sha256'], 'status': 'applied'} for e in self.base['files']]
        self.export = {'ledger_version': 0, 'tracking_schema': 'base', 'rows': self.rows}

    def check(self):
        return history.validate(self.manifest, ROOT, ['base'], 'base', self.export)

    def test_applied_and_failed(self):
        self.rows[-1]['status'] = 'failed'
        plan, mapped, attempts = self.check()
        self.assertEqual(len(plan), 10)
        self.assertEqual(len(mapped), 9)
        self.assertEqual(attempts[0][2], 'failed')
        self.assertNotIn(plan[-1][1]['path'], mapped)

    def test_drift_unknown_duplicate_and_version(self):
        for mutate in ('drift', 'unknown', 'duplicate', 'version', 'schema', 'status', 'missing_dependency'):
            with self.subTest(mutate=mutate):
                self.setUp()
                if mutate == 'drift': self.rows[0]['checksum'] = '0' * 64
                if mutate == 'unknown': self.rows[0]['filename'] = 'unknown.sql'
                if mutate == 'duplicate': self.rows.append(copy.deepcopy(self.rows[0]))
                if mutate == 'version': self.export['ledger_version'] = 1
                if mutate == 'schema': self.export['tracking_schema'] = 'other'
                if mutate == 'status': self.rows[0]['status'] = 'bogus'
                if mutate == 'missing_dependency': self.rows.pop(0)
                with self.assertRaises(ValueError): self.check()

    def test_graph_and_schema_rejected(self):
        with self.assertRaises(ValueError): history.validate(self.manifest, ROOT, ['base'], 'other', self.export)
        for kind in ('cycle', 'missing', 'checksum', 'collision'):
            with self.subTest(kind=kind):
                m = copy.deepcopy(self.manifest)
                if kind == 'cycle': m['packages'][0]['files'][0]['depends_on'] = [m['packages'][0]['files'][1]['path']]
                if kind == 'missing': m['packages'][0]['depends_on'] = ['missing']
                if kind == 'checksum': m['packages'][0]['files'][0]['sha256'] = '0' * 64
                if kind == 'collision': m['packages'].append(copy.deepcopy(m['packages'][0]))
                with self.assertRaises(ValueError): history.validate(m, ROOT, ['base'], 'base', self.export)

    def test_ambiguous_legacy_name_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            # Two valid qualified packages share the old directory basename and filename.
            boot = self.base['files'][0]
            source = ROOT / boot['path']
            paths = [boot['path'], 'database/ddl/projects/base/' + Path(boot['path']).name]
            for path in paths:
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(source.read_bytes())
            package = copy.deepcopy(self.base)
            package['files'] = [copy.deepcopy(boot)]
            second = copy.deepcopy(package)
            second['package_id'] = 'project/base'
            second['files'][0]['path'] = paths[1]
            second['files'][0].pop('bootstrap', None)
            m = {'manifest_version': 1, 'tracking_schema': 'base', 'packages': [package, second]}
            export = {'ledger_version': 0, 'tracking_schema': 'base', 'rows': [self.rows[0]]}
            with self.assertRaisesRegex(ValueError, 'ambígua'):
                history.validate(m, root, ['base'], 'base', export)

    def test_cli_offline_and_no_partial_output_on_error(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            path.write_text(json.dumps(self.export))
            cmd = [sys.executable, str(ROOT / 'scripts/ddl-history.py'), '--dry-run', '--package', 'base', '--schema', 'base', '--history', str(path)]
            env = dict(os.environ, PATH='')
            first = subprocess.run(cmd, capture_output=True, text=True, env=env)
            second = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(first.stdout.count('applied base@'), 10)
            self.rows[0]['checksum'] = '0' * 64
            path.write_text(json.dumps(self.export))
            failed = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(failed.stdout, '')

    def test_cli_rejects_duplicate_json_keys_at_all_levels(self):
        with tempfile.TemporaryDirectory() as d:
            manifest_path = Path(d) / 'manifest.json'
            history_path = Path(d) / 'history.json'
            original_manifest = json.dumps(self.manifest)
            original_history = json.dumps(self.export)
            cmd = [sys.executable, str(ROOT / 'scripts/ddl-history.py'), '--dry-run',
                   '--package', 'base', '--history', str(history_path), '--manifest', str(manifest_path)]
            cases = [
                ('history root', original_manifest, original_history.replace('"ledger_version": 0', '"ledger_version": 0, "ledger_version": 0', 1)),
                ('history row', original_manifest, original_history.replace('"status": "applied"', '"status": "failed", "status": "applied"', 1)),
                ('manifest root', original_manifest.replace('"manifest_version": 1', '"manifest_version": 1, "manifest_version": 1', 1), original_history),
                ('manifest entry', original_manifest.replace('"transaction": "transactional"', '"transaction": "invalid", "transaction": "transactional"', 1), original_history),
            ]
            for label, manifest, exported in cases:
                with self.subTest(label=label):
                    manifest_path.write_text(manifest)
                    history_path.write_text(exported)
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, '')
                    self.assertIn('chave JSON duplicada', result.stderr)


if __name__ == '__main__':
    unittest.main()
