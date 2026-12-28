#!/usr/bin/env python3
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('pg18-check-results.py').resolve()
spec = importlib.util.spec_from_file_location('results', SCRIPT)
results = importlib.util.module_from_spec(spec)
spec.loader.exec_module(results)
SHA, BASE, PROFILE = 'a' * 40, 'b' * 40, 'full'


def records(paths, sha=SHA, profile=PROFILE):
    checks = results.impact.report(paths, sha, BASE)['required']
    return [{'check': c, 'sha': sha, 'profile': profile, 'status': 'PASS'} for c in checks]


class ResultsTests(unittest.TestCase):
    def test_real_map_matrix(self):
        cases = {
            'database/ddl/base/0001.sql': {'ddl'},
            'docs/operations/pg18-impact.md': {'docs'},
            'nix/docs/start.md': {'docs', 'image'},
            'Dockerfile-18': {'image'},
            'examples/fastapi/main.py': {'integration'},
            'scripts/smoke-pg18-realtime-v2.sh': {'bridge'},
            'docker/pg18-postgrest-rls/init/001-api-rls.sql': {'ddl', 'integration', 'bridge'},
            '.github/workflows/ci.yml': {'control'},
        }
        for path, areas in cases.items():
            with self.subTest(path=path):
                self.assertEqual(results.impact.classify(path), areas)
                out = results.evaluate([path], SHA, BASE, PROFILE, records([path]))
                self.assertEqual(out['status'], 'PASS')
                self.assertEqual({s['check'] for s in out['stages']}, set(results.impact.report([path], SHA, BASE)['required']))

    def test_missing_skip_block_and_other_failures(self):
        paths = ['database/ddl/base/0001.sql']
        for state in ('SKIPPED', 'BLOCKED', 'FAIL', 'CANCELLED', 'TIMEOUT'):
            rec = records(paths)
            rec[0]['status'] = state
            out = results.evaluate(paths, SHA, BASE, PROFILE, rec)
            self.assertEqual(out['status'], 'BLOCKED')
            self.assertIn(state, [s['status'] for s in out['stages']])
        rec = records(paths)
        omitted = rec.pop()['check']
        out = results.evaluate(paths, SHA, BASE, PROFILE, rec)
        self.assertIn({'check': omitted, 'profile': PROFILE, 'status': 'MISSING'}, out['stages'])
        self.assertEqual(out['status'], 'BLOCKED')

    def test_sha_profile_unknown_and_duplicates(self):
        paths = ['docs/a.md']
        for field, value, state in [('sha', 'c' * 40, 'WRONG_SHA'), ('profile', 'slim', 'WRONG_PROFILE')]:
            rec = records(paths)
            rec[0][field] = value
            out = results.evaluate(paths, SHA, BASE, PROFILE, rec)
            self.assertEqual(out['status'], 'BLOCKED')
            self.assertIn(state, [s['status'] for s in out['stages']])
        self.assertEqual(results.evaluate(['unknown/path'], SHA, BASE, PROFILE, [])['status'], 'BLOCKED')
        for bad in (records(paths) + records(paths), records(paths) + [{'check': 'invented', 'sha': SHA, 'profile': PROFILE, 'status': 'PASS'}]):
            with self.assertRaises(ValueError):
                results.evaluate(paths, SHA, BASE, PROFILE, bad)
        with self.assertRaises(ValueError):
            results.evaluate([], SHA, BASE, PROFILE, [])

    def test_cli_real_git_diff(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                return subprocess.check_output(['git', '-C', directory, *args], stderr=subprocess.DEVNULL, text=True).strip()
            git('init')
            git('config', 'user.email', 'test@example.invalid')
            git('config', 'user.name', 'Test')
            (root / 'initial').write_text('base')
            git('add', 'initial')
            git('commit', '-m', 'base')
            base = git('rev-parse', 'HEAD')
            (root / 'docs').mkdir()
            (root / 'docs/a.md').write_text('change')
            git('add', 'docs/a.md')
            git('commit', '-m', 'docs')
            sha = git('rev-parse', 'HEAD')
            path = root / 'results.json'
            path.write_text(json.dumps({'results': records(['docs/a.md'], sha)}))
            cmd = [sys.executable, str(SCRIPT), '--base', base, '--sha', sha, '--profile', PROFILE, '--results', str(path)]
            run = subprocess.run(cmd, cwd=directory, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'], 'PASS')
            path.write_text('{"results":[{"check":"ci.yml:check-release-version","sha":"' + sha + '","profile":"full","status":"FAIL","status":"PASS"}]}')
            duplicate = subprocess.run(cmd, cwd=directory, capture_output=True, text=True)
            self.assertEqual(duplicate.returncode, 2)
            self.assertIn('chave JSON duplicada: status', duplicate.stderr)
            path.write_text('{"results":[],"results":[]}')
            duplicate = subprocess.run(cmd, cwd=directory, capture_output=True, text=True)
            self.assertEqual(duplicate.returncode, 2)
            self.assertIn('chave JSON duplicada: results', duplicate.stderr)
            path.write_text(json.dumps({'results': []}))
            run = subprocess.run(cmd, cwd=directory, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertTrue(all(s['status'] == 'MISSING' for s in json.loads(run.stdout)['stages']))
            cmd[cmd.index('--sha') + 1] = base
            self.assertEqual(subprocess.run(cmd, cwd=directory, capture_output=True).returncode, 2)


if __name__ == '__main__':
    unittest.main()
