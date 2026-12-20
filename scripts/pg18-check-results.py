#!/usr/bin/env python3
"""Evaluate declared check results against the impact of a Git commit."""
import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location('impact', Path(__file__).with_name('pg18-ci-impact.py'))
impact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impact)
SHA = re.compile(r'[0-9a-f]{40}\Z')
STATES = {'PASS', 'FAIL', 'SKIPPED', 'BLOCKED', 'CANCELLED', 'TIMEOUT'}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'chave JSON duplicada: {key}')
        obj[key] = value
    return obj


def evaluate(paths, sha, base, profile, records):
    if not SHA.fullmatch(sha) or not SHA.fullmatch(base) or sha == '0' * 40 or base == '0' * 40:
        raise ValueError('SHA e base devem ter 40 dígitos hexadecimais não nulos')
    if not isinstance(profile, str) or not profile.strip() or profile != profile.strip():
        raise ValueError('perfil inválido')
    if not isinstance(paths, list) or not paths or any(not isinstance(p, str) or not p for p in paths):
        raise ValueError('diff vazio ou inválido')
    if not isinstance(records, list):
        raise ValueError('results deve ser uma lista')
    selection = impact.report(paths, sha, base)
    required = set(selection['required'])
    indexed = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != {'check', 'sha', 'profile', 'status'}:
            raise ValueError('cada resultado deve conter check, sha, profile e status')
        check, rec_sha, rec_profile, status = (record[k] for k in ('check', 'sha', 'profile', 'status'))
        if not all(isinstance(v, str) for v in (check, rec_sha, rec_profile, status)):
            raise ValueError('campos de resultado devem ser strings')
        if check not in required:
            raise ValueError(f'check não selecionado: {check}')
        if check in indexed:
            raise ValueError(f'check duplicado: {check}')
        if status not in STATES:
            raise ValueError(f'estado inválido para {check}: {status}')
        indexed[check] = record
    stages = []
    for check in sorted(required):
        record = indexed.get(check)
        if record is None:
            result = 'MISSING'
        elif record['sha'] != sha:
            result = 'WRONG_SHA'
        elif record['profile'] != profile:
            result = 'WRONG_PROFILE'
        else:
            result = record['status']
        stages.append({'check': check, 'profile': profile, 'status': result})
    blocked = bool(selection['unclassified']) or not stages or any(s['status'] != 'PASS' for s in stages)
    return {'sha': sha, 'base': base, 'profile': profile, 'paths': selection['paths'],
            'unclassified': selection['unclassified'], 'stages': stages,
            'status': 'BLOCKED' if blocked else 'PASS'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, help='SHA completo da base')
    parser.add_argument('--sha', required=True, help='SHA completo do checkout alvo')
    parser.add_argument('--profile', required=True)
    parser.add_argument('--results', required=True, help='JSON com objeto {"results": [...]}')
    args = parser.parse_args()
    try:
        if not SHA.fullmatch(args.sha) or not SHA.fullmatch(args.base) or '0' * 40 in (args.sha, args.base):
            raise ValueError('SHA e base devem ter 40 dígitos hexadecimais não nulos')
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        if head != args.sha:
            raise ValueError('SHA alvo não corresponde ao HEAD do checkout')
        subprocess.run(['git', 'cat-file', '-e', args.base + '^{commit}'], check=True, capture_output=True)
        subprocess.run(['git', 'merge-base', '--is-ancestor', args.base, args.sha], check=True, capture_output=True)
        data = subprocess.check_output(['git', 'diff', '--name-only', '-z', '--no-renames', args.base, args.sha, '--'])
        import os
        paths = [os.fsdecode(p) for p in data.split(b'\0') if p]
        with open(args.results, encoding='utf-8') as file:
            payload = json.load(file, object_pairs_hook=unique_object)
        if not isinstance(payload, dict) or set(payload) != {'results'}:
            raise ValueError('JSON deve conter apenas results')
        result = evaluate(paths, args.sha, args.base, args.profile, payload['results'])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['status'] == 'PASS' else 1
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'results BLOCKED: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
