import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('host', Path(__file__).with_name('host.py'))
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)
IDENTITY = 'a0210a9c-dd76-478b-bee3-3b94d29c7e1c'


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.nix = Path(self.temp.name) / 'nix'
        (self.nix / 'store').mkdir(parents=True)
        self.root = self.nix / 'pg18-runner-cache-root'
        self.target = self.nix / 'store' / 'hash-pg18-cache-identity'
        self.target.write_text(host.PREFIX + IDENTITY + '\n')
        self.addCleanup(patch.stopall)
        patch.object(host, 'NIX', self.nix).start()
        patch.object(host, 'ROOT', self.root).start()
        patch.object(host, 'volume').start()
        self.command = patch.object(host, 'run', return_value=str(self.target)).start()

    def test_existing_cache_is_verified_without_mutation(self):
        self.root.symlink_to(self.target)
        host.initialize(IDENTITY)
        self.command.assert_called_once_with('nix', 'path-info', str(self.target))

    def test_init_registers_root_and_is_idempotent(self):
        def command(*args):
            if args[0] == 'nix-store':
                self.root.symlink_to(self.target)
            return str(self.target)
        self.command.side_effect = command
        host.initialize(IDENTITY)
        host.initialize(IDENTITY)
        self.assertEqual(sum(c.args[0] == 'nix-store' for c in self.command.call_args_list), 1)

    def test_wrong_identity_or_unregistered_store_fails(self):
        self.root.symlink_to(self.target)
        with self.assertRaisesRegex(ValueError, 'identity'):
            host.verify('different')
        self.command.return_value = ''
        with self.assertRaisesRegex(ValueError, 'registered'):
            host.verify(IDENTITY)

    def test_reject_non_store_root_and_regular_file(self):
        self.root.symlink_to(Path(self.temp.name))
        with self.assertRaises(ValueError):
            host.verify(IDENTITY)
        self.root.unlink()
        self.root.write_text('foreign')
        with self.assertRaises(ValueError):
            host.initialize(IDENTITY)


class HostChecks(unittest.TestCase):
    def test_volume_and_remote_store_rejected(self):
        with patch.object(host.os.path, 'ismount', return_value=False):
            with self.assertRaises(ValueError):
                host.volume()
        with patch.object(host.os.path, 'ismount', return_value=True), patch.object(host, 'NIX') as nix, patch.dict(os.environ, {'NIX_REMOTE': 'ssh://remote'}):
            nix.stat.return_value.st_dev = 2
            nix.parent.stat.return_value.st_dev = 1
            with self.assertRaisesRegex(ValueError, 'NIX_REMOTE'):
                host.volume()

    def test_check_rejects_containers_and_non_native_buildx(self):
        import subprocess
        def execute(containers, output, failure=False):
            calls = []
            def run(*args, env=None):
                if args[:2] == ('nix', '--version'):
                    return 'nix (Nix) 2.34.6'
                calls.append(args)
                self.assertTrue(Path(env['DOCKER_CONFIG']).is_dir())
                self.assertEqual(list(Path(env['DOCKER_CONFIG']).iterdir()), [])
                self.assertEqual(env['LC_ALL'], 'C')
                self.assertFalse(any(k.startswith(('BUILDX_', 'BUILDKIT_')) or
                                     (k.startswith('DOCKER_') and k != 'DOCKER_CONFIG') for k in env))
                if 'ps' in args:
                    return containers
                if 'buildx' in args:
                    if failure:
                        raise subprocess.CalledProcessError(1, args)
                    return output
                return '24.0.0'
            with patch.object(host, 'volume'), patch.object(host, 'verify'), patch.object(host.platform, 'system', return_value='Linux'), patch.object(host.platform, 'machine', return_value='x86_64'), patch.object(host.shutil, 'which', return_value='/bin/tool'), patch.object(host, 'run', side_effect=run), patch.object(host, 'SOCKET') as sock, patch.dict(os.environ, {'DOCKER_HOST': 'tcp://remote', 'DOCKER_CONTEXT': 'other', 'DOCKER_CONFIG': '/tmp/foreign', 'BUILDX_BUILDER': 'foreign', 'BUILDKIT_HOST': 'tcp://remote'}, clear=True):
                sock.stat.return_value.st_mode = 0o140000
                try:
                    host.check(IDENTITY)
                finally:
                    if calls:
                        self.assertEqual(calls[0], ('docker', '--host', 'unix:///var/run/docker.sock', 'version', '--format', '{{.Server.Version}}'))
                    if len(calls) >= 2:
                        self.assertEqual(calls[1], ('docker', '--host', 'unix:///var/run/docker.sock', 'ps', '-aq'))
                    if len(calls) == 3:
                        self.assertEqual(calls[2], ('docker', '--host', 'unix:///var/run/docker.sock', 'buildx', 'inspect'))
        real_output = 'Name:          default\nDriver:        docker\n\nNodes:\nName:      default\nEndpoint:  default\nStatus:    running'
        execute('', real_output)
        with self.assertRaisesRegex(ValueError, 'containers'):
            execute('some-container', real_output)
        for output in ('Name: x\nDriver: docker-container', 'Name: x',
                       'Driver: docker\nDriver: docker', 'Driver: docker\nDriver: docker-container', 'Driver: docker\nDriver:',
                       'Driver: dockers'):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, 'Buildx'):
                execute('', output)
        with self.assertRaises(subprocess.CalledProcessError):
            execute('', real_output, failure=True)

    def test_uuid_format(self):
        self.assertEqual(host.cache_id(IDENTITY), IDENTITY)
        with self.assertRaises(Exception):
            host.cache_id('not-a-uuid')


if __name__ == '__main__':
    unittest.main()
