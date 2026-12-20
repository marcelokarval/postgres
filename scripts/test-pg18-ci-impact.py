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
        self.assertIn('ci.yml:check-release-version', result['required'])

    def test_existing_runtime_proofs_and_release_groups(self):
        cases = {
            'docker/pg18-postgrest-rls/compose.pg18-postgrest-rls.yml': {'bridge', 'integration'},
            'docker/pg18-postgrest-rls/init/001-api-rls.sql': {'bridge', 'integration', 'ddl'},
            'docker/pg18-postgrest-rls/realtime/server.js': {'bridge', 'integration'},
            'scripts/smoke-pg18-full-parity.sh': {'image', 'integration'},
            'scripts/proof-prop4you-lfg-jsonschema-registry.sh': {'ddl', 'integration'},
            'scripts/proof-prop4you-lfg-projection-candidate-board.sh': {'ddl', 'integration'},
            'scripts/proof-prop4you-lfg-systemarea-autocomplete-geography.sh': {'ddl', 'integration'},
            'scripts/promote-pg18-stack.sh': {'image'},
            'docker/postgres18.portainer.stack.yml': {'image', 'integration'},
            'scripts/enable-kvm-preflight.sh': {'image'},
            'cloud-init/pg18-runner-user-data.tpl.yaml': {'image'},
            'scripts/run-pg18-persistent-nix-validate.sh': {'image'},
            'docs/releases/18.0.0.001-karval-pure-rc1.md': {'docs'},
            'tests/pg_upgrade/tests/01-schema.sql': {'integration'},
            'scripts/extract-prop4you-reiq-path-candidates.py': {'ddl'},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), expected)
        for path in ['scripts/proof-prop4you-lfg-new.sh', 'scripts/pg18-unknown.sh',
                     'docker/unclassified/service.yml']:
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), set())

    def test_wave_one_paths(self):
        cases = {
            'scripts/pg18-check-results.py': {'control'},
            'scripts/test-pg18-check-results.py': {'control'},
            'scripts/ddl-history.py': {'ddl'},
            'scripts/test-ddl-history.py': {'ddl'},
            'scripts/test-domain-migration.py': {'ddl'},
            'database/candidates/domain/example.sql': {'ddl', 'integration'},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), expected)
                self.assertEqual(impact.report([path], 'head', 'base')['unclassified'], [])

    def test_new_candidate_and_control_paths(self):
        cases = {
            'scripts/swarm-profile.py': {'image'},
            'scripts/test-swarm-profile.py': {'image'},
            'scripts/ddl-atomic.py': {'ddl'},
            'scripts/test-ddl-atomic.py': {'ddl'},
            'database/candidates/tenant/nested/example.sql': {'ddl', 'integration'},
            'database/candidates/jsonb/nested/example.sql': {'ddl', 'integration'},
            'packages/karval-pglite/tenant-candidate.mjs': {'ddl', 'integration'},
            'packages/karval-pglite/jsonb-candidate.mjs': {'ddl', 'integration'},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), expected)
                self.assertEqual(impact.report([path], 'head', 'base')['unclassified'], [])

    def test_new_work_paths(self):
        cases = {
            'scripts/test-swarm-load.py': {'image'},
            'scripts/test-atomic-pg18.py': {'ddl'},
            'scripts/ddl-lab-guard.py': {'ddl'},
            'scripts/test-ddl-lab-guard.py': {'ddl'},
            'scripts/proof-ddl-base-lab.sh': {'ddl', 'integration'},
            'scripts/proof-prop4you-ddl-lab.sh': {'ddl', 'integration'},
            'packages/karval-pglite/pool-candidate.mjs': {'ddl', 'integration'},
            'packages/karval-pglite/envelope-candidate.mjs': {'ddl', 'integration'},
            'database/candidates/tenant/0014_pool.sql': {'ddl', 'integration'},
            'database/candidates/tenant/test_pool.sql': {'ddl', 'integration'},
            'database/candidates/jsonb/0015_envelope.sql': {'ddl', 'integration'},
            'database/candidates/jsonb/test_envelope.sql': {'ddl', 'integration'},
            'examples/fastapi/sdk/generate.py': {'integration'},
            'examples/fastapi/tests/test_sdk_download.py': {'integration'},
            **{f'docs/operations/{name}.md': {'docs'} for name in (
                'swarm-load', 'atomic-pg18', 'ddl-lab-guard', 'tenant-pool',
                'jsonb-envelope', 'sdk-download', 'pg18-run-50615368170')},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), expected)
                self.assertFalse(impact.report([path], 'head', 'base')['unclassified'])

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
