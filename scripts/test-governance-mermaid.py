#!/usr/bin/env python3
"""Prove the Mermaid syntax gate against a valid tree and an invalid diagram."""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dependencies', required=True, type=Path,
                        help='directory containing node_modules/mermaid and jsdom')
    args = parser.parse_args()
    dependencies = args.dependencies.resolve()
    if not (dependencies / 'node_modules/mermaid').is_dir() or not (dependencies / 'node_modules/jsdom').is_dir():
        raise SystemExit('BLOCKED: install mermaid and jsdom in --dependencies')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(ROOT / 'docs', root / 'docs')
        for name in ('README.md', 'AGENTS.md'):
            shutil.copyfile(ROOT / name, root / name)
        runner = root / 'runner'
        runner.mkdir()
        shutil.copyfile(ROOT / 'scripts/check-mermaid.mjs', runner / 'check-mermaid.mjs')
        (runner / 'node_modules').symlink_to(dependencies / 'node_modules', target_is_directory=True)
        cmd = ['node', str(runner / 'check-mermaid.mjs')]
        valid = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if valid.returncode:
            raise SystemExit('BR-DOCSYNC-OK Mermaid failed:\n' + valid.stderr)
        print('BR-DOCSYNC-OK: Mermaid syntax PASS T0')
        page = root / 'docs/wave-0-3.md'
        page.write_text(page.read_text() + '\n```mermaid\nflowchart ???\n```\n')
        invalid = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if invalid.returncode == 0:
            raise SystemExit('BR-DOCSYNC-EX: invalid Mermaid was accepted')
        print('BR-DOCSYNC-EX: invalid Mermaid rejected PASS T0')


if __name__ == '__main__':
    main()
