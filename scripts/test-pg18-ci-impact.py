#!/usr/bin/env python3
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

spec = importlib.util.spec_from_file_location('impact', Path(__file__).with_name('pg18-ci-impact.py'))
impact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impact)

class ImpactTests(unittest.TestCase):
    def test_ddl_requires_install_and_domain(self):
        result = impact.report(['database/ddl/base/0001.sql'], 'head', 'base')
        self.assertEqual(result['areas'], ['ddl'])
        self.assertIn('ci.yml:check-release-version', result['required'])
        self.assertTrue(set(impact.ddl_checks()).issubset(result['required']))
        self.assertIn('DDL installation (no CI job)', result['required'])
        self.assertIn('domain regression (no PG18 CI job)', result['required'])

    def test_pg18_ddl_proof_paths(self):
        for path in ('scripts/test-ddl-dryrun-proof.py', 'scripts/run-ddl-pg18-proof.sh',
                     'database/tests/domain17/example.sql', 'database/tests/atomic17/example.sql'):
            with self.subTest(path=path):
                result = impact.report([path], 'head', 'base')
                self.assertEqual(result['areas'], ['ddl'])
                self.assertFalse(result['unclassified'])
                self.assertTrue(set(impact.ddl_checks()).issubset(result['required']))

    def test_ddl_matrix_rejects_missing_or_unknown_variant(self):
        workflow = Path(impact.__file__).resolve().parent.parent / '.github/workflows/openspec-coverage.yml'
        original = workflow.read_text()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'workflow.yml'
            for matrix in ('[vanilla]', '[vanilla, other]', '[vanilla, geo, geo]'):
                target.write_text(original.replace('[vanilla, geo]', matrix))
                with self.subTest(matrix=matrix), self.assertRaises(ValueError):
                    impact.ddl_checks(target)
            target.write_text(original)
            self.assertEqual(set(impact.ddl_checks(target)), {
                'openspec-coverage.yml:ddl-pg18-proof[vanilla]',
                'openspec-coverage.yml:ddl-pg18-proof[geo]',
            })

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

    def test_harness_and_t2_tools_are_control_paths(self):
        for path in ('scripts/run-pg18-t2.py', 'scripts/test-pg18-t2.py'):
            with self.subTest(path=path):
                result = impact.report([path], 'head', 'base')
                self.assertEqual(result['areas'], ['control'])
                self.assertFalse(result['unclassified'])
                self.assertIn('ci.yml:check-release-version', result['required'])

    def test_harness_paths_require_image_matrix_and_control(self):
        expected_image = set(impact.image_checks())
        for path in ('scripts/check-pg18-harness.py', 'scripts/test-pg18-harness.py'):
            with self.subTest(path=path):
                result = impact.report([path], 'head', 'base')
                self.assertEqual(result['areas'], ['control', 'image'])
                self.assertFalse(result['unclassified'])
                self.assertTrue(expected_image.issubset(result['required']))
                self.assertIn('ci.yml:check-release-version', result['required'])
                results_spec = importlib.util.spec_from_file_location(
                    'results', Path(__file__).with_name('pg18-check-results.py'))
                results = importlib.util.module_from_spec(results_spec)
                results_spec.loader.exec_module(results)
                sha, base, profile = 'a' * 40, 'b' * 40, 'hosted'
                records = [{'check': check, 'sha': sha, 'profile': profile, 'status': 'PASS'}
                           for check in result['required'] if check != 'pg18-validation.yml:pg18-sources']
                outcome = results.evaluate([path], sha, base, profile, records)
                self.assertEqual(outcome['status'], 'BLOCKED')
                self.assertIn({'check': 'pg18-validation.yml:pg18-sources',
                               'profile': profile, 'status': 'MISSING'}, outcome['stages'])

    def test_wave_one_paths(self):
        cases = {
            'scripts/pg18-check-results.py': {'control'},
            'scripts/pg18-runtime-proof.py': {'control'},
            'scripts/test-pg18-runtime-proof.py': {'control'},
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

    def test_wave_04_paths_are_classified(self):
        cases = {
            'scripts/test-pg187.py': {'control'},
            'scripts/test-projections-lab.py': {'ddl', 'integration'},
            'database/candidates/projections/example.sql': {'ddl', 'integration'},
            'workers/events_lab/test_example.py': {'integration'},
            'examples/fastapi/adapter_pool.py': {'integration'},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(impact.classify(path), expected)
                self.assertFalse(impact.report([path], 'head', 'base')['unclassified'])

    def test_ddl_test_paths_are_classified(self):
        for path in ('scripts/test-domain-projections.py', 'scripts/test-lab-lifecycle.py'):
            with self.subTest(path=path):
                selection = impact.report([path], 'head', 'base')
                self.assertEqual(selection['areas'], ['ddl'])
                self.assertFalse(selection['unclassified'])
                self.assertIn('DDL installation (no CI job)', selection['required'])
                self.assertIn('domain regression (no PG18 CI job)', selection['required'])

    def test_old_and_split_workflows_and_partial_matrices(self):
        old = "jobs:\n  pg18-build-and-checks:\n    steps: []\n  pg18-docker-runtime:\n    steps: []\n"
        split = ("jobs:\n  pg18-sources:\n    steps: []\n"
                 "  pg18-build:\n    strategy:\n      matrix:\n        phase: [full, slim]\n"
                 "    steps: []\n  pg18-checks:\n    strategy:\n      matrix:\n"
                 "        phase: [checks-extensions, checks-pgmq, checks-postgis, checks-packages]\n"
                 "    steps: []\n  pg18-docker-runtime:\n    steps: []\n")
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory, 'workflow.yml')
            workflow.write_text(old)
            self.assertEqual(set(impact.image_checks(workflow)), {
                'pg18-validation.yml:pg18-build-and-checks', 'pg18-validation.yml:pg18-docker-runtime'})
            workflow.write_text(split)
            with mock.patch.object(impact, 'WORKFLOW', workflow):
                selected = set(impact.report(['Dockerfile-18'], 'head', 'base')['required'])
            expected = {'pg18-validation.yml:pg18-sources', 'pg18-validation.yml:pg18-docker-runtime',
                        'pg18-validation.yml:pg18-build[full]', 'pg18-validation.yml:pg18-build[slim]',
                        *(f'pg18-validation.yml:pg18-checks[{phase}]' for phase in (
                            'checks-extensions', 'checks-pgmq', 'checks-postgis', 'checks-packages'))}
            self.assertEqual(selected, expected)
            for invalid in (split.replace(', slim', ''),
                            split.replace(', checks-pgmq', ''),
                            split.replace('        phase: [full, slim]\n',
                                          '        phase: [full, slim]\n        exclude: []\n'),
                            split.replace('        phase: [full, slim]\n',
                                          '        phase: [full, slim]\n        include: []\n'),
                            split.replace('pg18-sources:', 'pg18-missing:')):
                workflow.write_text(invalid)
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    impact.image_checks(workflow)

    def test_partial_split_results_are_blocked(self):
        results_spec = importlib.util.spec_from_file_location(
            'results', Path(__file__).with_name('pg18-check-results.py'))
        results = importlib.util.module_from_spec(results_spec)
        results_spec.loader.exec_module(results)
        checks = ['pg18-validation.yml:pg18-sources', 'pg18-validation.yml:pg18-docker-runtime',
                  'pg18-validation.yml:pg18-build[full]', 'pg18-validation.yml:pg18-build[slim]',
                  *(f'pg18-validation.yml:pg18-checks[{phase}]' for phase in (
                      'checks-extensions', 'checks-pgmq', 'checks-postgis', 'checks-packages'))]
        sha, base, profile = 'a' * 40, 'b' * 40, 'hosted'
        records = [{'check': check, 'sha': sha, 'profile': profile, 'status': 'PASS'}
                   for check in checks]
        with mock.patch.object(results.impact, 'image_checks', return_value=checks):
            self.assertEqual(results.evaluate(['Dockerfile-18'], sha, base, profile, records)['status'], 'PASS')
            for missing in checks:
                partial = [record for record in records if record['check'] != missing]
                outcome = results.evaluate(['Dockerfile-18'], sha, base, profile, partial)
                self.assertEqual(outcome['status'], 'BLOCKED')
                self.assertIn({'check': missing, 'profile': profile, 'status': 'MISSING'}, outcome['stages'])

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
