#!/usr/bin/env python3
"""Offline orchestration tests; no Docker, Nix or database is invoked."""
import contextlib
import importlib.util
import io
import os
import subprocess
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('run_t2', Path(__file__).with_name('run_t2.py'))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
SHA = 'a' * 40
RC_ID = 'sha256:' + '1' * 64
CANDIDATE = 'sha256:' + '2' * 64


class WrapperTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'docker.sock').touch()
        self.patch_is_socket = mock.patch.object(runner.stat, 'S_ISSOCK', return_value=True)
        self.patch_is_socket.start()
        self.addCleanup(self.patch_is_socket.stop)
        self.patch_socket = mock.patch.object(runner, 'SOCKET', self.root / 'docker.sock')
        self.patch_socket.start()
        self.addCleanup(self.patch_socket.stop)
        self.patch_tmp = mock.patch.object(runner, 'LOCK_DIR', self.root)
        self.patch_tmp.start()
        self.addCleanup(self.patch_tmp.stop)
        self.patch_env = mock.patch.dict(os.environ, {'NIX_CONFIG': 'safe-config'})
        self.patch_env.start()
        self.addCleanup(self.patch_env.stop)
        self.calls = []
        self.failure = None
        self.dirty = False
        self.extra = False
        self.rc_missing = False
        self.patch_invoke = mock.patch.object(runner, 'invoke', side_effect=self.invoke)
        self.patch_invoke.start()
        self.addCleanup(self.patch_invoke.stop)
        self.out = self.root / 'result'

    def invoke(self, args, env, output, *, allow_failure=False):
        self.calls.append(args)
        self.assertEqual(env['DOCKER_HOST'], 'unix:///var/run/docker.sock')
        self.assertEqual(env['PG18_DOCKER_NIX_SEED'], '1')
        self.assertNotIn('PG18_DOCKER_SEED_DIR', env)
        self.assertNotIn('PG18_DOCKER_SEED_SHA256', env)
        self.assertEqual(env['NIX_CONFIG'], 'safe-config')
        value = ''
        if args[0] == 'git':
            value = SHA if args[1] == 'rev-parse' else ('dirty' if self.dirty else '')
        elif args[:3] == ['docker', 'ps', '-aq']:
            value = ''
        elif args[:3] == ['docker', 'image', 'inspect']:
            if self.rc_missing and args[3] == runner.RC:
                raise ValueError('missing')
            value = RC_ID if args[3] == runner.RC else CANDIDATE
        elif args[0].endswith('python') or args[0].endswith('python3'):
            if args[1].endswith('run-pg18-t2.py'):
                bundle = Path(args[args.index('--output-dir') + 1])
                bundle.mkdir()
                (bundle / '00.log').write_text('sanitized')
                (bundle / 'manifest.json').write_text(json.dumps({'sha': SHA, 'image': CANDIDATE,
                    'results': [{'log': '00.log', 'sanitized': True, 'sha256': runner.digest(bundle / '00.log')}]}))
                if self.extra:
                    (bundle / 'raw-secret').write_text('secret')
            elif '--prepare-rc1' in args:
                Path(args[-1]).write_text('prepared')
                value = json.dumps({'source_sha256': runner.digest(runner.ROOT / 'scripts/smoke-pg18-full-parity.sh'), 'prepared_sha256': runner.digest(Path(args[-1])), 'removed_block_sha256': '31ca4e3b6e6e00fe72bab0f7802dc8d4551796bec195f613103267ee5944c3f1'})
            else:
                scratch = Path(args[args.index('--rc-log') + 1]).parent
                def report(label, identity):
                    return {'image_id': identity, **{field + '_sha256': runner.digest(scratch / (label + '.' + field)) for field in ('log', 'status', 'inspect')}}
                value = json.dumps({'result': 'structural_match', 'candidate_sha': SHA, 'rc1_registry_reference': runner.RC, 'rc1': report('rc', RC_ID), 'candidate': report('candidate', CANDIDATE)})
        else:
            value = 'secret raw data'
            if self.failure == 'smoke':
                output.write_text(value)
                return 1
        output.write_text(value)
        if self.failure == 'compare' and '--candidate-sha' in args:
            raise ValueError('comparison failed')
        return 0

    def test_success_publishes_only_declared_artifacts(self):
        output = io.StringIO()
        with mock.patch.dict(os.environ, {'PG18_DOCKER_SEED_DIR': '/inherited', 'PG18_DOCKER_SEED_SHA256': 'inherited', 'PG18_DOCKER_NIX_SEED': '0', 'NIX_CONFIG': 'safe-config'}), contextlib.redirect_stdout(output):
            runner.execute(self.out, SHA, True)
        self.assertIn('PG18 T2 executor started', output.getvalue())
        self.assertRegex(output.getvalue(), r'PG18 T2 executor finished duration=\d+s')
        self.assertNotIn('/inherited', output.getvalue())
        self.assertEqual({p.name for p in self.out.iterdir()}, {'00.log', 'manifest.json', 'preparation.json', 'comparison.json'})
        self.assertNotIn('secret', ''.join(p.read_text() for p in self.out.iterdir()))
        self.assertEqual(sum('run-pg18-t2.py' in ' '.join(a) for a in self.calls), 1)
        self.assertEqual(sum('--prepare-rc1' in a for a in self.calls), 1)
        self.assertEqual(sum('--expected-image-id' in a for a in self.calls), 2)
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith('.pg18-t2-')], [])

    def test_failures_never_publish(self):
        for mode in ('dirty', 'rc_missing', 'smoke', 'compare', 'extra'):
            with self.subTest(mode=mode):
                self.dirty = mode == 'dirty'
                self.rc_missing = mode == 'rc_missing'
                self.failure = mode if mode in ('smoke', 'compare') else None
                self.extra = mode == 'extra'
                with self.assertRaises(ValueError):
                    runner.execute(self.out, SHA, True)
                self.assertFalse(self.out.exists())

    def test_heartbeat_has_only_fixed_stage_and_duration(self):
        self.patch_invoke.stop()
        proc = mock.MagicMock()
        proc.__enter__.return_value = proc
        proc.wait.side_effect = [subprocess.TimeoutExpired('private', 60), 0]
        output = io.StringIO()
        runner.STAGE = 'executor'
        runner.STAGE_STARTED = 100.0
        with mock.patch.object(runner.subprocess, 'Popen', return_value=proc), \
             mock.patch.object(runner.time, 'monotonic', return_value=160.0), \
             contextlib.redirect_stdout(output):
            runner.invoke(['private'], {}, self.root / 'raw')
        self.assertEqual(output.getvalue(), 'PG18 T2 executor running duration=60s\n')

    def test_invalid_arguments_and_existing_output(self):
        for sha, isolated in [('bad', True), (SHA, False)]:
            with self.assertRaises(ValueError):
                runner.execute(self.out, sha, isolated)
        self.out.mkdir()
        with self.assertRaises(ValueError):
            runner.execute(self.out, SHA, True)
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
