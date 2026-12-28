#!/usr/bin/env python3
"""Inventário estático e observações opcionais de um runner confiável."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
DIGEST = 'sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f'
VERSION = re.compile(r'[0-9]+(?:\.[0-9]+){0,3}(?:[-+][A-Za-z0-9][A-Za-z0-9.-]{0,31})?')
IDENTIFIER = r'[A-Za-z_][A-Za-z0-9_]{0,62}'
CATEGORY_PATTERNS = {
    'binaries': re.compile(r'[A-Za-z_][A-Za-z0-9_-]{0,95}'),
    'installed_extensions': re.compile(IDENTIFIER),
    'preload': re.compile(IDENTIFIER),
    'exercised_functions': re.compile(IDENTIFIER + r'(?:\.' + IDENTIFIER + r')?'),
}
CATEGORIES = ('binaries', 'installed_extensions', 'preload', 'exercised_functions')


def inventory(root, commit, runner=None):
    paths = sorted((root / 'database/ddl').rglob('*.sql'))
    ddls = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        parts = path.relative_to(root / 'database/ddl').parts
        if parts[0] == 'base':
            package, maturity = 'base', 'accepted'
        elif parts[:2] == ('projects', 'prop4you'):
            package = '/'.join(parts[:-1])
            maturity = 'experimental'
        else:
            package, maturity = '/'.join(parts[:-1]), 'unclassified'
        ddls.append({'path': rel, 'package': package, 'maturity': maturity,
                     'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    result = {
        'schema_version': 1,
        'source_commit': commit,
        'source_tree_note': 'Arquivos DDL são lidos da árvore de trabalho; hashes refletem alterações locais.',
        'historical_rc': {
            'release': '18.0.0.001-karval-pure-rc1',
            'digest': DIGEST, 'postgres_version': '18.0',
            'preload': ['pg_stat_statements', 'pgaudit', 'pg_cron', 'pg_net', 'pg_tle', 'safeupdate'],
            'source': 'docs/releases/18.0.0.001-karval-pure-rc1.md',
            'version_source': 'docs/pg18-rc-publish-postgrest-rls-final-report.md',
            'scope': 'RC local histórica; não comprova execução atual nem produção.'},
        'ddl': ddls,
        'current': {'status': 'BLOCKED', 'reason': 'Runner não informado; prova permanece aberta.',
                    'binaries': [], 'installed_extensions': [], 'preload': [], 'exercised_functions': []}}
    if runner:
        try:
            proc = subprocess.run([str(runner)], capture_output=True, text=True, timeout=60, check=True)
            data = json.loads(proc.stdout)
            if not isinstance(data, dict) or set(data) != {'commit', 'digest', 'postgres_version', *CATEGORIES}:
                raise ValueError('contrato inválido')
            if data['commit'] != commit or data['digest'] != DIGEST:
                raise ValueError('commit ou digest divergente')
            if not isinstance(data['postgres_version'], str) or not VERSION.fullmatch(data['postgres_version']):
                raise ValueError('versão inválida')
            for category in CATEGORIES:
                values = data[category]
                if not isinstance(values, list) or any(not isinstance(x, str) or not CATEGORY_PATTERNS[category].fullmatch(x) for x in values) or len(values) != len(set(values)):
                    raise ValueError('categoria inválida: ' + category)
            result['current'] = {'status': 'OBSERVED', 'reason': 'Dados declarados pelo runner; provas e revisão independentes permanecem abertas.',
                                 'commit': commit, 'digest': DIGEST, 'postgres_version': data['postgres_version'],
                                 **{key: sorted(data[key]) for key in CATEGORIES}}
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError) as exc:
            # Never reproduce stdout, stderr, paths or arbitrary runner data.
            result['current']['reason'] = 'Runner indisponível, falhou ou retornou contrato/identidade inválidos; prova permanece aberta.'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runner', type=Path, help='executável confiável que retorna JSON do protocolo documentado')
    args = parser.parse_args()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    print(json.dumps(inventory(ROOT, commit, args.runner.resolve() if args.runner else None), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
