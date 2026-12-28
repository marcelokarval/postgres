#!/usr/bin/env python3
"""T0: validate generated stacks and rejection of unsafe inputs, without Docker."""
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/swarm-profile.py'
RELEASE = ['--profile', 'release', '--image', 'registry.example/db@sha256:' + 'a' * 64,
           '--memory-mib', '2048', '--shared-buffers-mib', '256', '--work-mem-mib', '2',
           '--maintenance-work-mem-mib', '64', '--max-connections', '40', '--pool-connections', '25',
           '--dedicated-connections', '5', '--admin-connections', '8',
           '--parallel-workers-per-gather', '2', '--autovacuum-workers', '3',
           '--overhead-mib', '512', '--margin-mib', '256', '--cpus', '2.5']


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def replace(argv, option, value):
    result = argv.copy()
    result[result.index(option) + 1] = value
    return result


class ProfileTests(unittest.TestCase):
    def test_local_preserves_stack_and_sets_runtime_values(self):
        result = run('--profile', 'local')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = yaml.safe_load(result.stdout)
        service = data['services']['postgres']
        self.assertEqual(service['image'], 'local/supabase-postgres:18-karval')
        self.assertEqual(service['deploy']['resources']['limits']['memory'], '2048M')
        self.assertIn('shared_buffers=256MB', service['command'])
        self.assertIn('max_connections=40', service['command'])
        self.assertIn('log_min_messages=warning', service['command'])
        self.assertIn('log_statement=none', service['command'])
        self.assertEqual(service['environment']['POSTGRES_PASSWORD'], '${POSTGRES_PASSWORD}')
        self.assertTrue(data['volumes']['postgres18_data']['external'])
        self.assertTrue(data['networks']['portainer_agent_network']['external'])
        self.assertIn('healthcheck', service)

    def test_release_digest_and_values_render(self):
        result = run(*RELEASE)
        self.assertEqual(result.returncode, 0, result.stderr)
        service = yaml.safe_load(result.stdout)['services']['postgres']
        self.assertEqual(service['image'], RELEASE[3])
        self.assertIn('reserved_connections=7', service['command'])
        self.assertIn('max_parallel_workers_per_gather=2', service['command'])

    def test_supported_references(self):
        for ref in ('registry.example/db', 'localhost:5000/team/my_db',
                    'registry.example:443/team/db:18-rc1', 'registry.example/a--b/c__d'):
            with self.subTest(ref=ref):
                result = run(*replace(RELEASE, '--image', ref + '@sha256:' + 'a' * 64))
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_invalid_configuration_without_output(self):
        cases = [
            ['--profile', 'release'],
            replace(RELEASE, '--image', 'registry.example/db:latest'),
            *[replace(RELEASE, '--image', ref + '@sha256:' + 'a' * 64) for ref in (
                'registry.example//db', 'registry.example/DB', 'registry.example:port/db',
                'registry.example:0/db', 'registry.example:65536/db', '-bad.example/db',
                'registry..example/db', 'registry.example/db/', 'registry.example/db@sha256:bad',
                'registry.example/db:bad:tag')],
            replace(RELEASE, '--image', 'registry.example/db@sha256:' + 'z' * 64),
            replace(RELEASE, '--shared-buffers-mib', '2048'),
            replace(RELEASE, '--shared-buffers-mib', '3072'),
            replace(RELEASE, '--work-mem-mib', '128'),
            replace(RELEASE, '--pool-connections', '30'),
            replace(RELEASE, '--admin-connections', '1'),
            replace(RELEASE, '--max-connections', '0'),
            replace(RELEASE, '--cpus', 'nan'),
            ['--profile', 'local', '--image', 'anything'],
        ]
        for case in cases:
            with self.subTest(case=case):
                result = run(*case)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')
                self.assertTrue(result.stderr)

    def test_budget_and_connection_boundaries(self):
        # Budget is 1456 MiB, and connection sum is 38.
        self.assertEqual(run(*replace(RELEASE, '--memory-mib', '1456')).returncode, 0)
        self.assertNotEqual(run(*replace(RELEASE, '--memory-mib', '1455')).returncode, 0)
        self.assertEqual(run(*replace(RELEASE, '--pool-connections', '27')).returncode, 0)
        self.assertNotEqual(run(*replace(RELEASE, '--pool-connections', '28')).returncode, 0)


if __name__ == '__main__':
    unittest.main()
