#!/usr/bin/env python3
"""Validate and print a static, offline DDL plan; never connects to a database."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r'^[a-z][a-z0-9_-]*(?:/[a-z][a-z0-9_-]*)*$')
HASH = re.compile(r'^[0-9a-f]{64}$')


def fail(message):
    raise ValueError(message)


def plan(manifest, root, targets):
    if manifest.get('manifest_version') != 1 or manifest.get('tracking_schema') != 'base':
        fail('versão de manifesto ou schema de tracking incompatível')
    packages, files, resolved_paths = {}, {}, set()
    for package in manifest.get('packages', []):
        pid = package.get('package_id')
        if not isinstance(pid, str) or not ID.fullmatch(pid) or pid in packages:
            fail(f'ID de pacote inválido ou duplicado: {pid}')
        if not isinstance(package.get('version'), str) or not package['version']:
            fail(f'versão ausente: {pid}')
        if not isinstance(package.get('depends_on'), list) or not isinstance(package.get('capabilities'), list) or not package['capabilities'] or not all(isinstance(x, str) and x for x in package['capabilities']):
            fail(f'metadados inválidos: {pid}')
        if not isinstance(package.get('files'), list) or not package['files']:
            fail(f'pacote sem arquivos: {pid}')
        packages[pid] = package
        for entry in package['files']:
            path = entry.get('path')
            if not isinstance(path, str) or not path.startswith('database/ddl/') or PurePosixPath(path).is_absolute() or '..' in PurePosixPath(path).parts or str(PurePosixPath(path)) != path or path in files or not path.endswith('.sql'):
                fail(f'caminho inválido ou duplicado: {path}')
            if not HASH.fullmatch(entry.get('sha256', '')) or entry.get('transaction') != 'transactional' or not isinstance(entry.get('depends_on'), list) or not isinstance(entry.get('capabilities'), list) or not entry['capabilities'] or not all(isinstance(x, str) and x for x in entry['capabilities']):
                fail(f'metadados inválidos: {path}')
            full = (root / path).resolve()
            if not full.is_relative_to((root / 'database/ddl').resolve()) or not full.is_file():
                fail(f'arquivo ausente ou fora da raiz: {path}')
            if full in resolved_paths:
                fail(f'destino de arquivo duplicado: {path}')
            resolved_paths.add(full)
            if hashlib.sha256(full.read_bytes()).hexdigest() != entry['sha256']:
                fail(f'checksum divergente: {path}')
            files[path] = (pid, entry)
    if not packages:
        fail('manifesto sem pacotes')
    boots = [p for p, (pid, e) in files.items() if e.get('bootstrap') is True]
    if boots != ['database/ddl/base/0001_install_tracking.sql'] or files[boots[0]][0] != 'base':
        fail('bootstrap base inválido')
    # Resolve both graphs globally, even for unselected packages.
    def ordered(nodes, deps):
        result, visiting, done = [], [], set()
        def visit(node):
            if node in visiting:
                fail('ciclo: ' + ' -> '.join(visiting + [node]))
            if node in done:
                return
            if node not in nodes:
                fail('dependência desconhecida: ' + ' -> '.join(visiting + [str(node)]))
            visiting.append(node)
            for dep in sorted(deps(node)):
                visit(dep)
            visiting.pop(); done.add(node); result.append(node)
        for node in sorted(nodes):
            visit(node)
        return result
    for pid, package in packages.items():
        if not all(isinstance(d, str) for d in package['depends_on']):
            fail(f'dependência inválida: {pid}')
    ordered(packages, lambda p: packages[p]['depends_on'])
    for path, (_, entry) in files.items():
        if not all(isinstance(d, str) for d in entry['depends_on']):
            fail(f'dependência inválida: {path}')
    def file_deps(path):
        pid, entry = files[path]
        return entry['depends_on'] + [f['path'] for dep in packages[pid]['depends_on'] for f in packages[dep]['files']]
    sequence = ordered(files, file_deps)
    wanted = set()
    def include(path):
        if path not in wanted:
            wanted.add(path)
            for dep in file_deps(path): include(dep)
    for target in targets:
        if target not in packages: fail(f'pacote desconhecido: {target}')
        for entry in packages[target]['files']: include(entry['path'])
    return [(files[p][0], files[p][1]) for p in sequence if p in wanted]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=ROOT / 'database/ddl/manifest.json')
    parser.add_argument('--package', action='append', required=True, help='ID qualificado; repetível')
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text())
        result = plan(manifest, ROOT, args.package)
        for pid, entry in result:
            print(f"{pid}@{next(p['version'] for p in manifest['packages'] if p['package_id'] == pid)} {entry['path']} sha256={entry['sha256']} transaction={entry['transaction']} capabilities={','.join(entry['capabilities'])} bootstrap={str(entry.get('bootstrap', False)).lower()}")
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
