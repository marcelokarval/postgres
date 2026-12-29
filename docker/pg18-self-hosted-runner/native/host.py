#!/usr/bin/env python3
"""Prepare or verify the persistent store for an exclusive native PG18 runner."""
import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid

NIX = Path('/nix')
ROOT = NIX / 'pg18-runner-state' / 'cache-root'
SOCKET = Path('/var/run/docker.sock')
PREFIX = 'pg18-runner-cache-v1:'


def run(*args, env=None):
    result = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=60, env=env)
    return result.stdout.strip()


def cache_id(value):
    try:
        if str(uuid.UUID(value)) != value:
            raise ValueError()
    except ValueError:
        raise argparse.ArgumentTypeError('cache-id must be a canonical UUID')
    return value


def volume():
    if not os.path.ismount(NIX) or NIX.stat().st_dev == NIX.parent.stat().st_dev:
        raise ValueError('/nix must be a separate mounted filesystem')
    if os.environ.get('NIX_REMOTE') or os.environ.get('NIX_STORE_DIR'):
        raise ValueError('NIX_REMOTE and NIX_STORE_DIR must be unset')


def verify(identity):
    if not ROOT.is_symlink():
        raise ValueError('cache root missing or not a symlink; run init-cache explicitly')
    target = ROOT.resolve(strict=True)
    if target.parent != NIX / 'store' or not target.is_file():
        raise ValueError('cache root must point to a local store file')
    if target.read_text(encoding='utf-8') != PREFIX + identity + '\n':
        raise ValueError('cache identity mismatch')
    if run('nix', 'path-info', str(target)) != str(target):
        raise ValueError('cache proof is not registered in the local store')


def initialize(identity):
    volume()
    if ROOT.is_symlink() or ROOT.exists():
        verify(identity)
        return
    with tempfile.TemporaryDirectory(prefix='pg18-cache-init-') as temp:
        sample = Path(temp) / 'pg18-cache-identity'
        sample.write_text(PREFIX + identity + '\n', encoding='utf-8')
        target = run('nix', 'store', 'add', '--mode', 'flat', str(sample))
        if Path(target).parent != NIX / 'store':
            raise ValueError('Nix returned a nonlocal store path')
        run('nix-store', '--add-root', str(ROOT), '--indirect', '--realise', target)
    verify(identity)


def check(identity):
    volume()
    verify(identity)
    if platform.system() != 'Linux' or platform.machine() != 'x86_64':
        raise ValueError('Linux x86_64 required')
    for name in ('nix', 'nix-store', 'docker', 'git', 'bash', 'python3', 'shellcheck', 'gzip', 'sha256sum'):
        if not shutil.which(name):
            raise ValueError('missing command: ' + name)
    if run('nix', '--version') != 'nix (Nix) 2.34.6':
        raise ValueError('Nix 2.34.6 required')
    if not stat.S_ISSOCK(SOCKET.stat().st_mode):
        raise ValueError('local Docker socket unavailable')
    docker = ('docker', '--host', 'unix:///var/run/docker.sock')
    # Match the executor: do not inherit Docker, Buildx or BuildKit configuration.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('DOCKER_', 'BUILDX_', 'BUILDKIT_'))}
    env['LC_ALL'] = 'C'
    with tempfile.TemporaryDirectory(prefix='pg18-docker-check-') as config:
        env['DOCKER_CONFIG'] = config
        run(*docker, 'version', '--format', '{{.Server.Version}}', env=env)
        if run(*docker, 'ps', '-aq', env=env):
            raise ValueError('dedicated Docker daemon contains containers')
        output = run(*docker, 'buildx', 'inspect', env=env)
        drivers = re.findall(r'^Driver:.*$', output, re.MULTILINE)
        if len(drivers) != 1 or not re.fullmatch(r'Driver:[ \t]*docker[ \t]*', drivers[0]):
            raise ValueError('selected Buildx driver must be native docker')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('init-cache', 'check'))
    parser.add_argument('--cache-id', default=os.environ.get('PG18_NIX_CACHE_ID'),
                        required=not os.environ.get('PG18_NIX_CACHE_ID'), type=cache_id,
                        help='public UUID recorded outside the persistent volume')
    args = parser.parse_args()
    try:
        (initialize if args.action == 'init-cache' else check)(args.cache_id)
        print('PG18 native host ' + args.action + ': OK')
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as exc:
        print('PG18 native host BLOCKED: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
