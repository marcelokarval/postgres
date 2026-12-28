#!/usr/bin/env python3
"""Validate a declared PG18 evidence bundle offline; never approve a release."""
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

impact = module('impact', 'pg18-ci-impact.py')
checks = module('results', 'pg18-check-results.py')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}\Z')
VERSION = re.compile(r'18\.[0-9]+(?:\.[0-9]+)?\Z')
DOCKER = 'pg18-validation.yml:pg18-docker-runtime'


def validate(payload, directory, required, pinned_version):
    if not isinstance(payload, dict) or set(payload) != {'sha', 'version', 'image', 'results'}:
        raise ValueError('manifesto exige sha, version, image e results')
    sha, version, image, records = (payload[k] for k in ('sha', 'version', 'image', 'results'))
    if not isinstance(sha, str) or not checks.SHA.fullmatch(sha) or sha == '0' * 40:
        raise ValueError('SHA inválido')
    if not isinstance(version, str) or not VERSION.fullmatch(version) or version != pinned_version:
        raise ValueError('versão PG18 inválida')
    if not isinstance(image, str) or not DIGEST.fullmatch(image) or image == 'sha256:' + '0' * 64:
        raise ValueError('digest da imagem inválido')
    required = set(required)
    if DOCKER not in required or 'pg18-validation.yml:pg18-sources' not in required:
        raise ValueError('layout combinado não fornece fases individuais')
    if not isinstance(records, list):
        raise ValueError('results deve ser lista')
    indexed = {}
    output = []
    seen_paths = set()
    seen_hashes = set()
    for rec in records:
        if not isinstance(rec, dict) or set(rec) != {'check', 'sha', 'version', 'status', 'log', 'sha256', 'sanitized', 'steps', 'image'}:
            raise ValueError('campos de resultado inválidos')
        check = rec['check']
        if not isinstance(check, str) or check not in required or check in indexed:
            raise ValueError('check desconhecido ou duplicado')
        indexed[check] = rec
        if (rec['sha'] != sha or rec['version'] != version or rec['status'] != 'PASS'
                or rec['image'] != (image if check == DOCKER else None)):
            raise ValueError('SHA, versão ou resultado divergente em ' + check)
        expected_steps = {'14-docker-build', '15-docker-image-test', 'full-parity-smoke'} if check == DOCKER else set()
        steps = rec['steps']
        if not isinstance(steps, dict) or set(steps) != expected_steps or any(v != 'PASS' for v in steps.values()):
            raise ValueError('etapas ausentes ou não aprovadas em ' + check)
        if rec['sanitized'] is not True or not isinstance(rec['log'], str) or not rec['log']:
            raise ValueError('log sanitizado não declarado em ' + check)
        log = Path(rec['log'])
        if log.is_absolute() or '..' in log.parts:
            raise ValueError('caminho de log inválido')
        target = (directory / log).resolve()
        if not target.is_relative_to(directory.resolve()) or not target.is_file() or not target.stat().st_size:
            raise ValueError('log ausente, vazio ou externo')
        if target in seen_paths:
            raise ValueError('caminho de log duplicado em ' + check)
        raw = target.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual in seen_hashes:
            raise ValueError('conteúdo de log duplicado em ' + check)
        seen_paths.add(target)
        seen_hashes.add(actual)
        if check == DOCKER:
            lines = raw.splitlines()
            ids = [(i, line) for i, line in enumerate(lines) if line.startswith(b'expected_image_id=')]
            successes = [i for i, line in enumerate(lines) if line == b'PG18_FULL_PARITY_SMOKE_OK']
            if (len(ids) != 1 or ids[0][1] != ('expected_image_id=' + image).encode()
                    or len(successes) != 1 or ids[0][0] >= successes[0]):
                raise ValueError('smoke exige identidade única e conclusão única em ordem em ' + check)
        if rec['sha256'] != actual:
            raise ValueError('hash divergente em ' + check)
        output.append({'check': check, 'log': rec['log'], 'sha256': actual})
    if set(indexed) != required:
        raise ValueError('checks ausentes: ' + ', '.join(sorted(required - set(indexed))))
    return {'status': 'COMPLETE_DECLARATION', 'candidate_only': True, 'sha': sha,
            'version': version, 'image': image, 'logs': sorted(output, key=lambda r: r['check'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    try:
        with args.manifest.open(encoding='utf-8') as file:
            payload = json.load(file, object_pairs_hook=checks.unique_object)
        head = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
        if not isinstance(payload, dict) or payload.get('sha') != head:
            raise ValueError('SHA não corresponde ao HEAD')
        workflow = '.github/workflows/pg18-validation.yml'
        committed = subprocess.check_output(['git', '-C', str(ROOT), 'show', head + ':' + workflow])
        if (ROOT / workflow).read_bytes() != committed:
            raise ValueError('workflow difere do SHA')
        config = subprocess.check_output(['git', '-C', str(ROOT), 'show', head + ':nix/config.nix'], text=True)
        matches = re.findall(r'"18"\s*=\s*\{\s*version\s*=\s*"(18\.[0-9]+(?:\.[0-9]+)?)"\s*;', config)
        if len(matches) != 1:
            raise ValueError('pin PG18 ausente ou ambíguo')
        result = validate(payload, args.manifest.resolve().parent, impact.image_checks(), matches[0])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('runtime proof BLOCKED: ' + str(exc), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
