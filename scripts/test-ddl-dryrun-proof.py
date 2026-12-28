#!/usr/bin/env python3
"""Exercise DDL-A through the planner CLI using isolated, synthetic files."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class DryRunProof(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'scripts').mkdir()
        shutil.copy2(ROOT / 'scripts/ddl-plan.py', self.root / 'scripts/ddl-plan.py')
        guard = self.root / 'guard'
        guard.mkdir()
        # A Python network attempt or a psql invocation fails the proof.
        (guard / 'sitecustomize.py').write_text(
            'import socket\n'
            'def blocked(*args, **kwargs):\n'
            '    raise RuntimeError("NETWORK ATTEMPT BLOCKED")\n'
            'socket.socket.connect = blocked\n'
            'socket.socket.connect_ex = blocked\n'
            'socket.create_connection = blocked\n'
        )
        psql = guard / 'psql'
        psql.write_text('#!/bin/sh\necho PSQL_ATTEMPT >&2\nexit 99\n')
        psql.chmod(0o755)
        self.env = dict(os.environ, PATH=str(guard), PYTHONPATH=str(guard),
                        DATABASE_URL='postgresql://offline.invalid/no_connection')
        def package(pid, path, deps=(), bootstrap=False):
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('-- synthetic fixture: ' + pid + '\n')
            entry = {'path': path, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                     'depends_on': [], 'transaction': 'transactional',
                     'capabilities': ['postgresql-18']}
            if bootstrap:
                entry['bootstrap'] = True
            return {'package_id': pid, 'version': '1', 'depends_on': list(deps),
                    'capabilities': ['postgresql-18'], 'files': [entry]}
        self.manifest = {'manifest_version': 1, 'tracking_schema': 'base', 'packages': [
            package('base', 'database/ddl/base/0001_install_tracking.sql', bootstrap=True),
            package('one/shared', 'database/ddl/one/shared/0001.sql', ['base']),
            package('two/shared', 'database/ddl/two/shared/0001.sql', ['one/shared']),
        ]}
        self.path = self.root / 'manifest.json'

    def run_cli(self, manifest):
        self.path.write_text(json.dumps(manifest))
        before = {p: p.read_bytes() for p in (self.root / 'database/ddl').rglob('*.sql')}
        result = subprocess.run([sys.executable, str(self.root / 'scripts/ddl-plan.py'),
                                 '--manifest', str(self.path), '--package', 'two/shared'],
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertNotIn('PSQL_ATTEMPT', result.stdout + result.stderr)
        self.assertNotIn('NETWORK ATTEMPT BLOCKED', result.stdout + result.stderr)
        self.assertNotIn(self.env['DATABASE_URL'], result.stdout + result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in (self.root / 'database/ddl').rglob('*.sql')})
        return result

    def test_ddl_a_acceptance(self):
        first = self.run_cli(self.manifest)
        second = self.run_cli(self.manifest)
        self.assertEqual((first.returncode, first.stderr), (0, ''))
        self.assertEqual((second.returncode, second.stderr), (0, ''))
        self.assertEqual(first.stdout, second.stdout)
        expected = [f"{p['package_id']}@1 {e['path']} sha256={e['sha256']} "
                    f"transaction=transactional capabilities=postgresql-18 bootstrap={str(e.get('bootstrap', False)).lower()}"
                    for p in self.manifest['packages'] for e in p['files']]
        self.assertEqual(first.stdout.splitlines(), expected)

    def test_ddl_a_exceptions(self):
        cases = []
        cycle = copy.deepcopy(self.manifest)
        cycle['packages'][1]['depends_on'] = ['two/shared']
        cases.append(('cycle', cycle, 'ciclo:', 'one/shared', 'two/shared'))
        duplicate = copy.deepcopy(self.manifest)
        duplicate['packages'][2]['package_id'] = 'one/shared'
        cases.append(('duplicate', duplicate, 'duplicado', 'one/shared'))
        missing = copy.deepcopy(self.manifest)
        missing['packages'][2]['depends_on'] = ['absent']
        cases.append(('unknown dependency', missing, 'dependência desconhecida', 'two/shared -> absent'))
        drift = copy.deepcopy(self.manifest)
        drift['packages'][1]['files'][0]['sha256'] = '0' * 64
        cases.append(('checksum', drift, 'checksum divergente', 'database/ddl/one/shared/0001.sql'))
        schema = copy.deepcopy(self.manifest)
        schema['tracking_schema'] = 'other'
        cases.append(('schema', schema, 'schema de tracking incompatível'))
        for name, manifest, *messages in cases:
            with self.subTest(case=name):
                result = self.run_cli(manifest)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')
                for message in messages:
                    self.assertIn(message, result.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
