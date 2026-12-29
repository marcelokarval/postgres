#!/usr/bin/env python3
"""Run the PG18 evidence executor and RC1 comparison on a disposable host."""
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[3]
SOCKET = Path('/var/run/docker.sock')
RC = 'registry.arthuragrelli.com/supabase-postgres@sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f'
ID = re.compile(r'sha256:[0-9a-f]{64}\Z')
SHA = re.compile(r'[0-9a-f]{40}\Z')
LOCK_DIR = Path('/tmp')
STAGE = 'preflight'
STAGE_STARTED = None


def stage(name):
    global STAGE, STAGE_STARTED
    now = time.monotonic()
    if STAGE_STARTED is not None:
        print(f'PG18 T2 {STAGE} finished duration={now - STAGE_STARTED:.0f}s', flush=True)
    STAGE = name
    STAGE_STARTED = now
    print(f'PG18 T2 {name} started', flush=True)


def finish():
    global STAGE_STARTED
    if STAGE_STARTED is not None:
        print(f'PG18 T2 {STAGE} finished duration={time.monotonic() - STAGE_STARTED:.0f}s', flush=True)
        STAGE_STARTED = None


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(argv, env, output, *, allow_failure=False):
    with output.open('wb') as stream:
        with subprocess.Popen(argv, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                              stdout=stream, stderr=subprocess.DEVNULL) as process:
            while True:
                try:
                    code = process.wait(timeout=60)
                    break
                except subprocess.TimeoutExpired:
                    print(f'PG18 T2 {STAGE} running duration={time.monotonic() - STAGE_STARTED:.0f}s', flush=True)
    if code and not allow_failure:
        raise ValueError('subprocess failed')
    return code


def text(path):
    if path.stat().st_size > 4096:
        raise ValueError('unexpected command output')
    return path.read_text(encoding='utf-8').strip()


def inspect(ref, env, path):
    invoke(['docker', 'image', 'inspect', ref, '--format', '{{.Id}}'], env, path)
    value = text(path)
    if not ID.fullmatch(value) or value == 'sha256:' + '0' * 64:
        raise ValueError('invalid image identity')
    return value


def publish(source, destination):
    # Linux renameat2 ensures an existing destination can never be replaced.
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(source), -100, os.fsencode(destination), 1):
        raise OSError(ctypes.get_errno(), 'cannot publish')


def execute(destination, expected, isolated):
    global STAGE_STARTED
    STAGE_STARTED = None
    stage('preflight')
    if not isolated or not SHA.fullmatch(expected):
        raise ValueError('invalid authorization or SHA')
    destination = Path(os.path.abspath(destination))
    parent = destination.parent.resolve(strict=True)
    destination = parent / destination.name
    if destination.is_relative_to(ROOT.resolve()) or os.path.lexists(destination):
        raise ValueError('invalid output location')
    if not stat.S_ISSOCK(SOCKET.stat().st_mode):
        raise ValueError('local Docker socket unavailable')
    lock_path = LOCK_DIR / ('pg18-t2-wrapper-' + str(os.getuid()) + '.lock')
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+') as lock:
        st = os.fstat(lock.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_nlink != 1:
            raise ValueError('invalid lock')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with tempfile.TemporaryDirectory(prefix='.pg18-t2-', dir=parent) as tmp:
            scratch = Path(tmp)
            env = {k: v for k, v in os.environ.items() if not k.startswith(('DOCKER_', 'PG18_', 'GIT_', 'BUILDX_', 'BUILDKIT_'))}
            config = scratch / 'docker-config'
            config.mkdir(mode=0o700)
            env.update(DOCKER_HOST='unix:///var/run/docker.sock', DOCKER_CONFIG=str(config), TMPDIR=str(scratch), PG18_DOCKER_NIX_SEED='1')
            capture = scratch / 'capture'
            def git(*args):
                invoke(['git', *args], env, capture)
                return text(capture)
            def clean():
                if git('rev-parse', 'HEAD') != expected or git('status', '--porcelain', '--untracked-files=all'):
                    raise ValueError('checkout identity or cleanliness changed')
            clean()
            invoke(['docker', 'ps', '-aq'], env, capture)
            if text(capture):
                raise ValueError('daemon not empty')
            stage('rc1-inspect')
            rc_id = inspect(RC, env, scratch / 'rc.inspect')
            stage('executor')
            bundle = scratch / 'bundle'
            invoke([sys.executable, str(ROOT / 'scripts/run-pg18-t2.py'), '--isolated-daemon',
                    '--docker-socket', str(SOCKET), '--output-dir', str(bundle)], env, capture)
            manifest = json.loads((bundle / 'manifest.json').read_text())
            candidate = manifest['image']
            if manifest['sha'] != expected or not isinstance(candidate, str) or not ID.fullmatch(candidate) or candidate == rc_id:
                raise ValueError('candidate identity mismatch')
            if inspect(candidate, env, scratch / 'candidate.inspect') != candidate or inspect(RC, env, scratch / 'rc.inspect') != rc_id:
                raise ValueError('image identity changed')
            stage('preparation')
            compare = str(ROOT / 'tests/pg_upgrade/scripts/compare_pg18_rc1.py')
            prepared = scratch / 'rc-smoke.sh'
            invoke([sys.executable, compare, '--prepare-rc1', str(prepared)], env, bundle / 'preparation.json')
            prep = json.loads((bundle / 'preparation.json').read_text())
            if (set(prep) != {'source_sha256', 'prepared_sha256', 'removed_block_sha256'} or
                prep['source_sha256'] != digest(ROOT / 'scripts/smoke-pg18-full-parity.sh') or
                prep['prepared_sha256'] != digest(prepared) or
                prep['removed_block_sha256'] != '31ca4e3b6e6e00fe72bab0f7802dc8d4551796bec195f613103267ee5944c3f1'):
                raise ValueError('invalid preparation')
            stage('smoke')
            for label, script, image, image_id in [('rc', prepared, RC, rc_id),
                    ('candidate', ROOT / 'scripts/smoke-pg18-full-parity.sh', candidate, candidate)]:
                status = invoke(['bash', str(script), '--image', image, '--expected-image-id', image_id,
                                 '--name', 'pg18-t2-' + uuid.uuid4().hex], env, scratch / (label + '.log'), allow_failure=True)
                (scratch / (label + '.status')).write_text(str(status) + '\n')
                if status:
                    raise ValueError('smoke failed')
            stage('comparison')
            invoke([sys.executable, compare, '--rc-log', str(scratch / 'rc.log'), '--rc-status', str(scratch / 'rc.status'),
                    '--rc-inspect', str(scratch / 'rc.inspect'), '--rc-id', rc_id,
                    '--candidate-log', str(scratch / 'candidate.log'), '--candidate-status', str(scratch / 'candidate.status'),
                    '--candidate-inspect', str(scratch / 'candidate.inspect'), '--candidate-id', candidate,
                    '--candidate-sha', expected], env, bundle / 'comparison.json')
            comparison = json.loads((bundle / 'comparison.json').read_text())
            if (comparison.get('result') != 'structural_match' or comparison.get('candidate_sha') != expected or
                comparison.get('rc1_registry_reference') != RC):
                raise ValueError('invalid comparison')
            for label, key, identity in [('rc', 'rc1', rc_id), ('candidate', 'candidate', candidate)]:
                item = comparison[key]
                if (item.get('image_id') != identity or any(item.get(field + '_sha256') != digest(scratch / (label + '.' + suffix))
                    for field, suffix in [('log', 'log'), ('status', 'status'), ('inspect', 'inspect')])):
                    raise ValueError('invalid comparison identity or hashes')
            stage('publication')
            clean()
            # Only the executor's declared, sanitized logs are eligible for publication.
            results = manifest['results']
            logs = [item['log'] for item in results]
            if (not logs or len(set(logs)) != len(logs) or
                any(not isinstance(n, str) or not re.fullmatch(r'[0-9]{2}\.log', n) for n in logs) or
                any(item.get('sanitized') is not True or item.get('sha256') != digest(bundle / item['log']) for item in results) or
                {p.name for p in bundle.iterdir()} != set(logs) | {'manifest.json', 'preparation.json', 'comparison.json'} or
                any(not p.is_file() or p.is_symlink() for p in bundle.iterdir())):
                raise ValueError('invalid evidence bundle')
            publish(bundle, destination)
            finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    parser.add_argument('--expected-sha', required=True)
    parser.add_argument('--isolated-daemon', action='store_true', required=True)
    args = parser.parse_args()
    try:
        execute(args.output_dir, args.expected_sha, args.isolated_daemon)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        finish()
        print('PG18 T2 BLOCKED: ' + STAGE, file=sys.stderr)
        return 1
    print('PG18 T2 evidence ready')
    return 0


if __name__ == '__main__':
    sys.exit(main())
