#!/usr/bin/env python3
"""T0: onboarding content and reservation checks in a clean local clone."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args, cwd=ROOT, ok=True):
    result = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if (result.returncode == 0) != ok:
        raise AssertionError(f'{args}: {result.returncode}\n{result.stdout}\n{result.stderr}')
    return result


def check(root):
    base = root / 'docs/platform/agents'
    required = ['README.md', 'design-review.md', 'pgmq.md', 'fastapi.md', 'pglite.md',
                *['templates/' + n + '.md' for n in ('README', 'adr', 'migration', 'funcao', 'policy', 'evento', 'contrato', 'prova')]]
    for name in required:
        assert (base / name).is_file(), f'ausente: {name}'
    for page in base.rglob('*.md'):
        for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', page.read_text(encoding='utf-8')):
            if '://' not in target:
                assert (page.parent / target).exists(), f'link ausente: {page}: {target}'
    for page, target in ((root / 'AGENTS.md', 'docs/platform/agents/README.md'),
                         (base / 'README.md', 'templates/README.md'),
                         (base / 'templates/README.md', 'funcao.md')):
        links = re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', page.read_text(encoding='utf-8'))
        assert target in links, f'navegação ausente: {page}: {target}'
        assert (page.parent / target).is_file(), f'destino ausente: {target}'
    function = (base / 'templates/funcao.md').read_text(encoding='utf-8').lower()
    assert all(word in function for word in ('select', 'positivo', 'negativo', 'incremental', 'checklist'))
    with tempfile.TemporaryDirectory() as temp:
        registry = str(Path(temp) / 'reservas.json')
        cmd = [sys.executable, str(root / 'scripts/onboarding-reservations.py'), '--registry', registry]
        contenders = [subprocess.Popen([*cmd, 'reserve', '--owner', owner, 'docs/concorrente.sql'],
                                       cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                      for owner in ('concorrente-a', 'concorrente-b')]
        results = [(process.returncode, *output) for process in contenders
                   for output in [process.communicate()]]
        assert sorted(code for code, _, _ in results) == [0, 1], results
        assert any('AGUARDANDO' in err for _, _, err in results), results
        run(*cmd, 'reserve', '--owner', 'a', 'docs/exemplo', cwd=root)
        collision = run(*cmd, 'reserve', '--owner', 'b', 'docs/exemplo/funcao.sql', cwd=root, ok=False)
        assert 'AGUARDANDO' in collision.stderr
        run(*cmd, 'release', '--owner', 'b', 'docs/exemplo', cwd=root, ok=False)
        run(*cmd, 'reserve', '--owner', 'b', '../fora', cwd=root, ok=False)
        run(*cmd, 'reserve', '--owner', 'b', 'docs/outro.sql', cwd=root)
        run(*cmd, 'release', '--owner', 'a', 'docs/exemplo', cwd=root)
        run(*cmd, 'reserve', '--owner', 'b', 'docs/exemplo/funcao.sql', cwd=root)
    print('PASS T0: guias, links, função e reservas; colisão permanece aguardando')


def main():
    if sys.argv[1:] == ['--internal']:
        check(ROOT)
        return
    if sys.argv[1:]:
        raise SystemExit('uso: python3 scripts/test-onboarding.py')
    with tempfile.TemporaryDirectory() as temp:
        clone = Path(temp) / 'clone'
        run('git', 'clone', '--quiet', '--no-local', str(ROOT), str(clone))
        patch = subprocess.run(['git', 'diff', '--cached', '--binary', 'HEAD'], cwd=ROOT, stdout=subprocess.PIPE, check=True).stdout
        if patch:
            subprocess.run(['git', 'apply', '--index', '-'], cwd=clone, input=patch, check=True)
        run(sys.executable, 'scripts/test-onboarding.py', '--internal', cwd=clone)
        # Negative fixture: missing linked checklist must fail in this clean clone.
        (clone / 'docs/platform/agents/design-review.md').unlink()
        run(sys.executable, 'scripts/test-onboarding.py', '--internal', cwd=clone, ok=False)
    print('PASS T0: clone limpo (HEAD + staged); fixture negativa rejeitada')
    print('BLOCKED: execução SQL/PGlite/PG18 e revisão independente não cobertas por T0')


if __name__ == '__main__':
    main()
