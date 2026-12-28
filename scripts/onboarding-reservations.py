#!/usr/bin/env python3
"""Consultative, cross-worktree file reservations on a shared local filesystem."""
import argparse
import fcntl
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile


def normalize(value):
    p = PurePosixPath(value)
    if p.is_absolute() or not p.parts or any(x in ('.', '..') for x in value.split('/')):
        raise ValueError(f'caminho inválido: {value}')
    return str(p)


def overlaps(a, b):
    return a == b or a.startswith(b + '/') or b.startswith(a + '/')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--registry', required=True, type=Path)
    sub = parser.add_subparsers(dest='action', required=True)
    for name in ('reserve', 'release'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--owner', required=True)
        cmd.add_argument('paths', nargs='+')
    sub.add_parser('list')
    args = parser.parse_args()
    if not args.registry.is_absolute():
        parser.error('registry deve ser absoluto e compartilhado')
    if args.action != 'list' and not args.owner.strip():
        parser.error('owner não pode ser vazio')
    args.registry.parent.mkdir(parents=True, exist_ok=True)
    with open(str(args.registry) + '.lock', 'a', encoding='utf-8') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = json.loads(args.registry.read_text(encoding='utf-8')) if args.registry.exists() else {}
        if not isinstance(records, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in records.items()):
            raise ValueError('registro inválido')
        if args.action == 'list':
            print(json.dumps(records, ensure_ascii=False, sort_keys=True, indent=2))
            return
        paths = [normalize(p) for p in args.paths]
        if args.action == 'reserve':
            for path in paths:
                for existing, owner in records.items():
                    if owner != args.owner and overlaps(path, existing):
                        raise ValueError(f'AGUARDANDO: {path} conflita com {existing}, owner {owner}; dividir escopo explicitamente')
            records.update({p: args.owner for p in paths})
        else:
            for path in paths:
                if records.get(path) != args.owner:
                    raise ValueError(f'reserva ausente ou de outro owner: {path}')
            for path in paths:
                del records[path]
        fd, temp = tempfile.mkstemp(dir=args.registry.parent, prefix='.reservas-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(records, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, args.registry)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
        print('OK')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
