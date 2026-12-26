#!/usr/bin/env python3
"""End-to-end executor tests using a temporary Git repository and command doubles."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parent.parent
IMAGE = 'sha256:' + 'a' * 64


class ExecutorTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        for name in ('scripts/run-pg18-t2.py', 'scripts/pg18-runtime-proof.py', 'scripts/pg18-ci-impact.py',
                     'scripts/pg18-check-results.py', '.github/workflows/pg18-validation.yml', 'nix/config.nix'):
            dest = self.repo / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(SOURCE / name, dest)
        self.write('scripts/check-pg18-harness.py', r"""import os
from pathlib import Path
assert Path.cwd() == Path(__file__).resolve().parent.parent
assert not (Path.cwd() / '.git').exists()
with open(os.environ['EVENTS'], 'a') as f: f.write('preflight\n')
if os.environ.get('FAIL_PREFLIGHT') == '1': raise SystemExit(1)
print('ShellCheck: psql_18')
if os.environ.get('PREFLIGHT_MISSING') != '1': print('ShellCheck: psql_18_slim')
""")
        self.write('scripts/validate-pg18.sh', r"""#!/usr/bin/env python3
import os, sys
from pathlib import Path
phase = 'all'
args = sys.argv[1:]
if '--phase' in args: phase = args[args.index('--phase')+1]
if phase == 'all' and '--skip-docker-build' in args:
 assert args[args.index('--image-tag')+1] == 'sha256:' + 'a' * 64
steps = {
 'sources':['00-sources'], 'full':['01-psql_18_bin'], 'slim':['02-psql_18_slim_bin'],
 'checks-extensions':['03-ext-pg_jsonschema','04-ext-pgaudit','07-ext-vector','08-ext-pg_cron','09-ext-pg_net'],
 'checks-pgmq':['05-ext-pg18-pgmq'], 'checks-postgis':['06-ext-pg18-postgis'],
 'checks-packages':['10-check-psql_18','11-check-psql_18_slim','12-check-postgresql_18_debug','13-check-postgresql_18_src'],
 'all':['14-docker-build' if '--skip-docker-test' in args else '15-docker-image-test']}
with open(os.environ['EVENTS'], 'a') as f: f.write(phase + ':' + steps[phase][0] + '\n')
if os.environ.get('FAIL_VALIDATE') == '1': raise SystemExit(1)
if phase == 'all' and '--skip-docker-build' in args and os.environ.get('FAIL_DOCKER_TEST') == '1':
 tmp = Path(os.environ['TMPDIR'])
 assert tmp.is_absolute()
 artifact = tmp / 'harness-preserved' / 'secret.log'
 artifact.parent.mkdir()
 artifact.write_text('raw-secret')
 Path(os.environ['EVENTS'] + '.tmpdir').write_text(str(tmp))
 raise SystemExit(1)
print('raw-secret-that-must-not-be-published')
for step in steps[phase]:
 if os.environ.get('MISSING_STEP') != step:
  print('[2025-01-02 03:04:05] DONE  ' + step)
  if os.environ.get('DUPLICATE_STEP') == step: print('[2025-01-02 03:04:05] DONE  ' + step)
if os.environ.get('MISSING_FINISH') != phase:
 print('[2025-01-02 03:04:05] PG18 validation phase ' + phase + ' finished successfully')
""")
        self.write('scripts/smoke-pg18-full-parity.sh', f'''#!/bin/sh
[ "$FAIL_SMOKE" != 1 ] || exit 1
[ "$1" = --image ] && [ "$2" = {IMAGE} ] && [ "$3" = --expected-image-id ] && [ "$4" = {IMAGE} ] || exit 1
[ "$REORDER_SMOKE" != 1 ] || echo PG18_FULL_PARITY_SMOKE_OK
[ "$MISSING_IMAGE" = 1 ] || echo expected_image_id={IMAGE}
[ "$DUP_IMAGE" != 1 ] || echo expected_image_id={IMAGE}
echo "PostgreSQL ${{FAKE_VERSION:-18.7}} on test"
[ "$EARLY_SUCCESS" != 1 ] || echo PG18_FULL_PARITY_SMOKE_OK
[ "$MISSING_SUCCESS" = 1 ] || echo PG18_FULL_PARITY_SMOKE_OK
[ "$DUP_SUCCESS" != 1 ] || echo PG18_FULL_PARITY_SMOKE_OK
exit 0
''')
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        docker = self.bin / 'docker'
        docker.write_text(f'#!/bin/sh\ncase "$1 $2" in\n "ps -aq") [ "$OCCUPIED" != 1 ] || echo occupied;;\n "image inspect") echo "${{FAKE_IMAGE:-{IMAGE}}}";;\n *) exit 1;;\nesac\n')
        docker.chmod(0o755)
        for cmd in (['git', 'init', '-q'], ['git', 'config', 'user.email', 'test@example.invalid'],
                    ['git', 'config', 'user.name', 'test'], ['git', 'add', '.'], ['git', 'commit', '-qm', 'fixture']):
            subprocess.run(cmd, cwd=self.repo, check=True)
        (self.base / 'docker.sock').touch()
        (self.bin / 'sitecustomize.py').write_text('import stat\nstat.S_ISSOCK = lambda mode: True\n')
        self.addCleanup(self.temp.cleanup)

    def write(self, name, text):
        path = self.repo / name
        path.write_text(text)
        path.chmod(0o755)

    def run_executor(self, **variables):
        env = os.environ.copy()
        env.update(variables)
        env['PATH'] = str(self.bin) + os.pathsep + env['PATH']
        env['PYTHONPATH'] = str(self.bin)
        env['EVENTS'] = str(self.base / 'events')
        return subprocess.run([sys.executable, str(self.repo / 'scripts/run-pg18-t2.py'), '--output-dir',
                               str(self.base / 'out'), '--docker-socket', str(self.base / 'docker.sock'),
                               '--isolated-daemon'], cwd=self.repo, env=env, text=True, capture_output=True)

    def test_success_and_verifier_cli(self):
        result = self.run_executor()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.base / 'out/manifest.json'
        data = json.loads(manifest.read_text())
        self.assertEqual(data['image'], IMAGE)
        self.assertEqual(len(data['results']), 8)
        events = (self.base / 'events').read_text().splitlines()
        self.assertEqual(events[0], 'preflight')
        self.assertEqual(events[1], 'sources:00-sources')
        for path in (self.base / 'out').iterdir():
            self.assertNotIn('raw-secret-that-must-not-be-published', path.read_text())
        checked = subprocess.run([sys.executable, str(self.repo / 'scripts/pg18-runtime-proof.py'), str(manifest)], capture_output=True)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        (self.base / 'out/00.log').write_text('tampered')
        checked = subprocess.run([sys.executable, str(self.repo / 'scripts/pg18-runtime-proof.py'), str(manifest)], capture_output=True)
        self.assertNotEqual(checked.returncode, 0)

    def test_fail_closed(self):
        for variables in ({'FAIL_VALIDATE': '1'}, {'FAIL_SMOKE': '1'}, {'OCCUPIED': '1'},
                          {'FAKE_IMAGE': 'invalid'}, {'FAKE_VERSION': '18.999'},
                          {'FAIL_PREFLIGHT': '1'}, {'PREFLIGHT_MISSING': '1'},
                          {'MISSING_STEP': '00-sources'}, {'DUPLICATE_STEP': '01-psql_18_bin'},
                          {'MISSING_FINISH': 'checks-packages'}, {'MISSING_STEP': '14-docker-build'},
                          {'MISSING_STEP': '15-docker-image-test'}, {'DUP_IMAGE': '1'},
                          {'DUP_SUCCESS': '1'}, {'EARLY_SUCCESS': '1'}, {'REORDER_SMOKE': '1'},
                          {'MISSING_IMAGE': '1'}, {'MISSING_SUCCESS': '1'}):
            with self.subTest(variables=variables):
                shutil.rmtree(self.base / 'out', ignore_errors=True)
                (self.base / 'events').unlink(missing_ok=True)
                result = self.run_executor(**variables)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertFalse((self.base / 'out/manifest.json').exists())
                if 'FAIL_PREFLIGHT' in variables or 'PREFLIGHT_MISSING' in variables:
                    self.assertEqual((self.base / 'events').read_text().splitlines(), ['preflight'])

    def test_harness_failure_cleans_private_tmpdir(self):
        result = self.run_executor(FAIL_DOCKER_TEST='1')
        self.assertNotEqual(result.returncode, 0)
        scratch = Path((self.base / 'events.tmpdir').read_text())
        self.assertTrue(scratch.is_absolute())
        self.assertFalse(scratch.exists())
        self.assertFalse((self.base / 'out/manifest.json').exists())
        self.assertNotIn('raw-secret', result.stdout + result.stderr)

    def test_dirty_checkout_blocks(self):
        (self.repo / 'untracked').write_text('change')
        self.assertNotEqual(self.run_executor().returncode, 0)
        self.assertFalse((self.base / 'out/manifest.json').exists())


if __name__ == '__main__':
    unittest.main()
