#!/usr/bin/env python3
"""Execute a candidate PG18 evidence bundle on a dedicated local Docker daemon."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent.parent
PHASES = ('sources', 'full', 'slim', 'checks-extensions', 'checks-pgmq', 'checks-postgis', 'checks-packages')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}\Z')
PHASE_STEPS = {
    'sources': ('00-sources',), 'full': ('01-psql_18_bin',),
    'slim': ('02-psql_18_slim_bin',),
    'checks-extensions': ('03-ext-pg_jsonschema', '04-ext-pgaudit', '07-ext-vector', '08-ext-pg_cron', '09-ext-pg_net'),
    'checks-pgmq': ('05-ext-pg18-pgmq',), 'checks-postgis': ('06-ext-pg18-postgis',),
    'checks-packages': ('10-check-psql_18', '11-check-psql_18_slim', '12-check-postgresql_18_debug', '13-check-postgresql_18_src'),
}
STAMP = r'\[[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}\] '


def run_logged(argv, env, cwd, output):
    # Raw output is private and temporary. Do not include it in errors or evidence.
    with output.open('wb') as stream:
        result = subprocess.run(argv, cwd=cwd, env=env, stdout=stream, stderr=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError('comando falhou: ' + Path(argv[0]).name)


def lines(path):
    # Bound memory even if a subprocess writes an arbitrarily long line.
    with path.open('rb') as stream:
        while chunk := stream.readline(4096):
            if not chunk.endswith(b'\n') and len(chunk) == 4096:
                while chunk and not chunk.endswith(b'\n'):
                    chunk = stream.readline(4096)
                continue
            yield chunk.rstrip(b'\r\n').decode('utf-8', 'replace')


def check_order(observed, expected, message):
    count = 0
    for item in observed:
        if count >= len(expected) or item != expected[count]:
            raise ValueError(message)
        count += 1
    if count != len(expected):
        raise ValueError(message)


def check_validation(path, phase, steps):
    def markers():
        for line in lines(path):
            match = re.fullmatch(STAMP + r'DONE  (\S+)', line)
            if match:
                yield 'step:' + match.group(1)
            if re.fullmatch(STAMP + r'PG18 validation phase \S+ finished successfully', line):
                yield 'finish:' + line.split('phase ', 1)[1].split(' ', 1)[0]
    expected = ['step:' + step for step in steps] + ['finish:' + phase]
    check_order(markers(), expected, 'conclusões do validador ausentes, duplicadas ou fora de ordem')


def check_smoke(path, image, version):
    def markers():
        for line in lines(path):
            if line.startswith('expected_image_id='):
                yield ('image', line)
            elif line.startswith('PG18_FULL_PARITY_SMOKE_OK'):
                yield ('success', line)
            elif re.match(r'^PostgreSQL 18\.[0-9]+', line):
                match = re.match(r'^PostgreSQL (18\.[0-9]+(?:\.[0-9]+)?)(?:\s|$)', line)
                yield ('version', match.group(1) if match else 'invalid')
    check_order(markers(), [('image', 'expected_image_id=' + image), ('version', version),
                            ('success', 'PG18_FULL_PARITY_SMOKE_OK')],
                'identidade, versão ou conclusão do smoke inválida')


def command(argv, env, capture=False):
    result = subprocess.run(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, check=False)
    if result.returncode:
        raise ValueError('comando falhou: ' + Path(argv[0]).name)
    return result.stdout.decode('utf-8', 'strict') if capture else ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True, help='diretório novo, fora do checkout')
    parser.add_argument('--docker-socket', type=Path, required=True, help='socket Unix de daemon local dedicado')
    parser.add_argument('--isolated-daemon', action='store_true', required=True,
                        help='confirma daemon e host de testes dedicados e isolados')
    args = parser.parse_args()
    try:
        socket = args.docker_socket.resolve(strict=True)
        if not stat.S_ISSOCK(socket.stat().st_mode):
            raise ValueError('docker-socket deve ser socket Unix local')
        destination = args.output_dir.resolve()
        if destination.is_relative_to(ROOT.resolve()):
            raise ValueError('output-dir deve ficar fora do checkout')
        env = os.environ.copy()
        env.pop('DOCKER_CONTEXT', None)
        env['DOCKER_HOST'] = 'unix://' + str(socket)
        env['DOCKER_API_VERSION'] = '' if 'DOCKER_API_VERSION' not in env else env['DOCKER_API_VERSION']
        if not env['DOCKER_API_VERSION']:
            env.pop('DOCKER_API_VERSION')
        sha = command(['git', 'rev-parse', 'HEAD'], env, True).strip()
        if command(['git', 'status', '--porcelain', '--untracked-files=all'], env, True).strip():
            raise ValueError('checkout deve estar limpo')
        config = command(['git', 'show', sha + ':nix/config.nix'], env, True)
        versions = re.findall(r'"18"\s*=\s*\{\s*version\s*=\s*"(18\.[0-9]+(?:\.[0-9]+)?)"\s*;', config)
        if len(versions) != 1:
            raise ValueError('pin PG18 ausente ou ambíguo')
        version = versions[0]
        if command(['docker', 'ps', '-aq'], env, True).strip():
            raise ValueError('daemon dedicado contém contêineres')
        destination.mkdir(mode=0o700, parents=False, exist_ok=False)
        records = []
        def record(check, text, image=None, steps=None):
            name = f'{len(records):02d}.log'
            data = text.encode()
            (destination / name).write_bytes(data)
            records.append(dict(check=check, sha=sha, version=version, status='PASS', log=name,
                                sha256=hashlib.sha256(data).hexdigest(), sanitized=True,
                                steps=steps or {}, image=image))
        with tempfile.TemporaryDirectory(prefix='pg18-t2-') as scratch:
            run_env = dict(env, TMPDIR=str(Path(scratch).resolve()))
            source = Path(scratch) / 'source'
            source.mkdir()
            archive = Path(scratch) / 'source.tar'
            with archive.open('wb') as stream:
                result = subprocess.run(['git', 'archive', sha], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.DEVNULL)
            if result.returncode:
                raise ValueError('falha ao exportar o SHA')
            with tarfile.open(archive) as bundle:
                bundle.extractall(source, filter='data')
            raw = Path(scratch) / 'command.stdout'
            run_logged([sys.executable, str(source / 'scripts/check-pg18-harness.py')], run_env, source, raw)
            check_order((line for line in lines(raw) if line.startswith('ShellCheck: ')),
                        ['ShellCheck: psql_18', 'ShellCheck: psql_18_slim'],
                        'preflight não confirmou os dois harnesses')
            validate = str(source / 'scripts/validate-pg18.sh')
            for phase in PHASES:
                run_logged([validate, '--phase', phase, '--skip-docker-build', '--skip-docker-test',
                            '--log-dir', str(Path(scratch) / phase)], run_env, source, raw)
                check_validation(raw, phase, PHASE_STEPS[phase])
                job = 'pg18-sources' if phase == 'sources' else ('pg18-build' if phase in ('full', 'slim') else 'pg18-checks')
                check = 'pg18-validation.yml:' + job + ('' if phase == 'sources' else '[' + phase + ']')
                record(check, f'check={check}\nphase={phase}\nexit=0\nsha={sha}\nversion={version}\n')
            tag = 'pg18-t2-local:' + uuid.uuid4().hex
            common = ['--skip-nix-builds', '--log-dir', str(Path(scratch) / 'docker')]
            run_logged([validate, *common, '--skip-docker-test', '--image-tag', tag], run_env, source, raw)
            check_validation(raw, 'all', ('14-docker-build',))
            image = command(['docker', 'image', 'inspect', tag, '--format', '{{.Id}}'], env, True).strip()
            if not DIGEST.fullmatch(image) or image == 'sha256:' + '0' * 64:
                raise ValueError('ID da imagem inválido')
            run_logged([validate, *common, '--skip-docker-build', '--image-tag', image], run_env, source, raw)
            check_validation(raw, 'all', ('15-docker-image-test',))
            run_logged([str(source / 'scripts/smoke-pg18-full-parity.sh'), '--image', image,
                        '--expected-image-id', image, '--name', 'pg18-t2-' + uuid.uuid4().hex], run_env, source, raw)
            check_smoke(raw, image, version)
            check = 'pg18-validation.yml:pg18-docker-runtime'
            record(check, f'check={check}\nsha={sha}\nversion={version}\nexpected_image_id={image}\nPG18_FULL_PARITY_SMOKE_OK\n', image,
                   {step: 'PASS' for step in ('14-docker-build', '15-docker-image-test', 'full-parity-smoke')})
        if command(['git', 'rev-parse', 'HEAD'], env, True).strip() != sha or command(['git', 'status', '--porcelain', '--untracked-files=all'], env, True).strip():
            raise ValueError('checkout mudou durante execução')
        candidate = destination / 'candidate.json'
        candidate.write_text(json.dumps(dict(sha=sha, version=version, image=image, results=records), indent=2) + '\n')
        try:
            command([sys.executable, str(ROOT / 'scripts/pg18-runtime-proof.py'), str(candidate)], env)
            candidate.rename(destination / 'manifest.json')
        finally:
            candidate.unlink(missing_ok=True)
        print('Candidato verificado: ' + str(destination / 'manifest.json'))
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print('T2 executor BLOCKED: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
