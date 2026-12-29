"""Contract tests for the manually dispatched self-hosted workflow."""
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/pg18-validation-self-hosted.yml'


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
        cls.steps = cls.workflow['jobs']['pg18-validation']['steps']
        cls.by_name = {step['name']: step for step in cls.steps}

    def test_dispatch_defaults_and_step_order(self):
        inputs = self.workflow['on']['workflow_dispatch']['inputs']
        self.assertEqual(inputs['t2_isolated']['type'], 'boolean')
        self.assertEqual(inputs['t2_isolated']['default'], 'false')
        self.assertEqual(inputs['docker_test']['default'], 'true')
        self.assertEqual(inputs['legacy_regression']['default'], 'false')
        self.assertEqual(inputs['timeout_minutes']['options'], ['120', '240', '360'])
        self.assertEqual(inputs['timeout_minutes']['default'], '360')
        self.assertEqual(self.workflow['jobs']['pg18-validation']['timeout-minutes'], "${{ inputs.timeout_minutes == '120' && 120 || inputs.timeout_minutes == '240' && 240 || 360 }}")
        self.assertEqual(self.workflow['concurrency']['group'], '${{ github.workflow }}-${{ github.ref }}-${{ github.run_id }}')
        self.assertEqual(self.workflow['concurrency']['cancel-in-progress'], 'false')
        names = [step['name'] for step in self.steps]
        ordered = ['Check local host mode', 'Authorize isolated T2', 'Checkout repo', 'Preflight dedicated host',
                   'Test native T2 tools', 'Check isolated T2 host', 'Run isolated T2', 'Upload isolated T2 evidence']
        self.assertEqual(sorted(ordered, key=names.index), ordered)

    def test_local_host_mode(self):
        guard = self.by_name['Check local host mode']
        for requested, host, succeeds in [('true', 'true', True), ('true', '', False),
                                           ('true', 'TRUE', False), ('false', 'true', False),
                                           ('false', '', True), ('false', 'false', True)]:
            env = os.environ | {'T2_REQUESTED': requested, 'PG18_T2_HOST': host}
            result = subprocess.run(['bash', '-c', guard['run']], env=env, capture_output=True)
            self.assertEqual(result.returncode == 0, succeeds, (requested, host))

    def test_authorization_positive_and_negative(self):
        guard = self.by_name['Authorize isolated T2']
        self.assertEqual(guard['if'], '${{ inputs.t2_isolated }}')
        valid = {'T2_REPOSITORY': 'marcelokarval/postgres', 'T2_REF': 'refs/heads/develop',
                 'T2_DOCKER_TEST': 'true', 'T2_LEGACY': 'false', 'T2_CONFIRM': 'true'}
        for key, bad in [('T2_REPOSITORY', 'other/repo'), ('T2_REF', 'refs/heads/main'),
                         ('T2_REF', 'refs/tags/develop'), ('T2_DOCKER_TEST', 'false'),
                         ('T2_LEGACY', 'true'), ('T2_CONFIRM', ''), ('T2_CONFIRM', 'TRUE')]:
            env = os.environ | valid | {key: bad}
            result = subprocess.run(['bash', '-c', guard['run']], env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0, (key, bad))
        result = subprocess.run(['bash', '-c', guard['run']], env=os.environ | valid, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(guard['env']['T2_CONFIRM'], '${{ vars.PG18_T2_ISOLATED }}')

    def test_modes_and_evidence_are_separated(self):
        for name in ('Run PG18 build/check validation', 'Set up Docker Buildx',
                     'Run PG18 Dockerfile-18 validation', 'Upload validation logs'):
            self.assertIn('!inputs.t2_isolated', self.by_name[name]['if'])
        self.assertIn('inputs.docker_test', self.by_name['Set up Docker Buildx']['if'])
        self.assertEqual(self.by_name['Run opt-in legacy extension checks']['if'], '${{ inputs.legacy_regression }}')
        self.assertEqual(self.by_name['Check isolated T2 host']['env']['PG18_NIX_CACHE_ID'], '${{ vars.PG18_NIX_CACHE_ID }}')
        for name in ('Test native T2 tools', 'Check isolated T2 host', 'Run isolated T2'):
            self.assertEqual(self.by_name[name]['env']['PYTHONDONTWRITEBYTECODE'], '1')
        self.assertEqual(self.by_name['Test native T2 tools']['run'], "python3 -m unittest discover -s docker/pg18-self-hosted-runner/native -p 'test_*.py' -v")
        self.assertEqual(self.by_name['Check isolated T2 host']['run'],
                         'python3 docker/pg18-self-hosted-runner/native/host.py check')
        run = self.by_name['Run isolated T2']['run']
        self.assertIn('test ! -e "$RUNNER_TEMP/pg18-t2-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"', run)
        self.assertIn('python3 docker/pg18-self-hosted-runner/native/run_t2.py --output-dir "$RUNNER_TEMP/pg18-t2-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" --expected-sha "$GITHUB_SHA" --isolated-daemon', run)
        upload = self.by_name['Upload isolated T2 evidence']
        self.assertEqual(upload['if'], '${{ success() && inputs.t2_isolated }}')
        self.assertEqual([p.rsplit('/', 1)[-1] for p in upload['with']['path'].splitlines()],
                         ['manifest.json', '*.log', 'comparison.json', 'preparation.json'])
        self.assertEqual(upload['with']['if-no-files-found'], 'error')


if __name__ == '__main__':
    unittest.main()
