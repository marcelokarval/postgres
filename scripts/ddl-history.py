#!/usr/bin/env python3
"""Validate an exported legacy ledger and print an offline DDL plan."""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('ddl_plan', ROOT / 'scripts/ddl-plan.py')
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'chave JSON duplicada: {key}')
        result[key] = value
    return result


def validate(manifest, root, targets, schema, history):
    if schema != manifest.get('tracking_schema') or schema != 'base':
        raise ValueError('schema de tracking incompatível')
    # Validate the complete graph and all file hashes, even outside selected targets.
    all_plan = planner.plan(manifest, root, [p['package_id'] for p in manifest['packages']])
    selected = planner.plan(manifest, root, targets)
    if not isinstance(history, dict) or type(history.get('ledger_version')) is not int or history['ledger_version'] != 0:
        raise ValueError('versão de ledger desconhecida')
    if history.get('tracking_schema') != schema or not isinstance(history.get('rows'), list):
        raise ValueError('exportação de ledger incompatível')
    candidates = {}
    for pid, entry in all_plan:
        path = Path(entry['path'])
        candidates.setdefault((path.parent.name, path.name), []).append((pid, entry))
    mapped, attempts, seen = {}, [], set()
    for row in history['rows']:
        if not isinstance(row, dict):
            raise ValueError('linha de histórico inválida')
        name, filename, checksum, status = (row.get(k) for k in ('package_name', 'filename', 'checksum', 'status'))
        if not all(isinstance(v, str) for v in (name, filename, checksum, status)) or not re.fullmatch(r'[0-9a-f]{64}', checksum) or status not in ('applied', 'failed', 'skipped'):
            raise ValueError('linha de histórico inválida')
        key = (name, filename)
        if key in seen:
            raise ValueError(f'linha histórica duplicada: {name}/{filename}')
        seen.add(key)
        matches = candidates.get(key, [])
        if len(matches) != 1:
            raise ValueError(f'origem histórica desconhecida ou ambígua: {name}/{filename}')
        pid, entry = matches[0]
        if checksum != entry['sha256']:
            raise ValueError(f'checksum histórico divergente: {name}/{filename}')
        if status == 'applied':
            mapped[entry['path']] = pid
        else:
            attempts.append((pid, entry['path'], status))
    packages = {p['package_id']: p for p in manifest['packages']}
    entries = {e['path']: (pid, e) for pid, e in all_plan}
    for path in mapped:
        pid, entry = entries[path]
        dependencies = entry['depends_on'] + [e['path'] for dep in packages[pid]['depends_on'] for e in packages[dep]['files']]
        for dep in dependencies:
            if dep not in mapped:
                raise ValueError(f'dependência não aplicada: {path} -> {dep}')
    return selected, mapped, attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', required=True)
    parser.add_argument('--package', action='append', required=True)
    parser.add_argument('--schema', default='base')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'database/ddl/manifest.json')
    parser.add_argument('--history', type=Path, required=True, help='exportação JSON do ledger legado')
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(), object_pairs_hook=unique_object)
        history = json.loads(args.history.read_text(), object_pairs_hook=unique_object)
        selected, mapped, attempts = validate(manifest, ROOT, args.package, args.schema, history)
        versions = {p['package_id']: p['version'] for p in manifest['packages']}
        print(f'tracking_schema={args.schema} ledger_version=0')
        for pid, entry in selected:
            state = 'applied' if entry['path'] in mapped else 'pending'
            print(f"{state} {pid}@{versions[pid]} {entry['path']} sha256={entry['sha256']} transaction={entry['transaction']} capabilities={','.join(entry['capabilities'])}")
        for pid, path, status in sorted(attempts):
            print(f'attempt {status} {pid} {path}')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
