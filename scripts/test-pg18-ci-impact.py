#!/usr/bin/env python3
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('impact', Path(__file__).with_name('pg18-ci-impact.py'))
impact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impact)

class ImpactTests(unittest.TestCase):
    def test_ddl_requires_install_and_domain(self):
        result = impact.report(['database/ddl/base/0001.sql'], 'head', 'base')
        self.assertEqual(result['areas'], ['ddl'])
        self.assertIn('ci.yml:check-release-version', result['required'])
        self.assertIn('DDL installation (no CI job)', result['required'])
        self.assertIn('domain regression (no PG18 CI job)', result['required'])

    def test_docs_do_not_select_nix(self):
        result = impact.report(['docs/operations/pg18-impact.md'], 'head', 'base')
        self.assertEqual(result['areas'], ['docs'])
        self.assertFalse(any('pg18-build' in check for check in result['required']))
        self.assertIn('ci.yml:check-release-version', result['required'])
        self.assertEqual(impact.classify('nix/docs/start-here.md'), {'image', 'docs'})

    def test_image_bridge_and_integration(self):
        result = impact.report(['Dockerfile-18', 'scripts/smoke-pg18-realtime-v2.sh',
                                'examples/fastapi/main.py'], 'head', 'base')
        self.assertEqual(result['areas'], ['bridge', 'image', 'integration'])
        self.assertIn('pg18-validation.yml:pg18-docker-runtime', result['required'])
        self.assertIn('bridge PG18 integration (no CI job)', result['required'])

    def test_unknown_does_not_become_success(self):
        result = impact.report(['new-unknown/path'], 'head', 'base')
        self.assertEqual(result['unclassified'], ['new-unknown/path'])
        self.assertEqual(result['required'], [])

    def test_real_diff_blocks_unknown_and_reports_sha(self):
        with tempfile.TemporaryDirectory() as directory:
            def git(*args):
                return subprocess.check_output(['git', '-C', directory, *args], stderr=subprocess.DEVNULL).decode().strip()
            git('init')
            git('config', 'user.email', 'test@example.invalid')
            git('config', 'user.name', 'Test')
            Path(directory, 'initial').write_text('base')
            git('add', 'initial')
            git('commit', '-m', 'base')
            base = git('rev-parse', 'HEAD')
            Path(directory, 'unknown').write_text('new')
            git('add', 'unknown')
            git('commit', '-m', 'change')
            event = Path(directory, 'event.json')
            event.write_text(json.dumps({'before': base}))
            env = dict(os.environ, GITHUB_EVENT_NAME='push', GITHUB_EVENT_PATH=str(event))
            proc = subprocess.run([sys.executable, str(Path(impact.__file__).resolve())],
                                  cwd=directory, env=env, text=True, capture_output=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result['sha'], git('rev-parse', 'HEAD'))
            self.assertEqual(result['unclassified'], ['unknown'])

    def test_mixed_and_duplicate_are_deterministic(self):
        paths = ['docs/a.md', 'database/ddl/a.sql', 'docs/a.md']
        self.assertEqual(impact.report(paths, 'a', 'b'), impact.report(list(reversed(paths)), 'a', 'b'))
        self.assertEqual(impact.report(paths, 'a', 'b')['areas'], ['ddl', 'docs'])

if __name__ == '__main__':
    unittest.main()
