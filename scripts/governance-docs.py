#!/usr/bin/env python3
"""Reusable T0 checks for proposed governance work (no deployment authorization)."""
import hashlib
import re
import shlex
import shutil
from pathlib import Path, PurePosixPath


def topology(change, adr=None, metric=None, approval=None):
    """Return disposition; evidence strings point to reviewable decision records."""
    if change not in ('module', 'fdw', 'second-cluster'):
        raise ValueError('unknown topology change')
    if change == 'module':
        return 'current-phase'
    if not all(isinstance(v, str) and v.strip() for v in (adr, metric, approval)):
        return 'BLOCKED: future topology requires ADR, metric and approval'
    return 'review-required: evidence supplied; no deployment authorization'


def migrations(proposed, reserved, applied):
    """Validate package filenames and immutable applied bytes against a trusted ledger.

    proposed is {filename: bytes}; reserved is {four-digit prefix: filename};
    applied is {filename: sha256}, from the trusted installation ledger.
    """
    numbers = {}
    for name, content in proposed.items():
        if not isinstance(content, bytes) or not re.fullmatch(r'[0-9]{4}_[a-z][a-z0-9]*(?:_[a-z0-9]+)*\.sql', name):
            raise ValueError(f'invalid migration name or content: {name}')
        prefix = name[:4]
        if prefix in numbers or (prefix in reserved and reserved[prefix] != name):
            raise ValueError(f'prefix already reserved: {prefix}')
        numbers[prefix] = name
    for name, digest in applied.items():
        if name not in proposed or hashlib.sha256(proposed[name]).hexdigest() != digest:
            raise ValueError(f'applied migration removed, renamed or changed: {name}')


def readiness(task, reservations):
    for field in ('scope', 'owner', 'criteria', 'proof'):
        if not isinstance(task.get(field), str) or not task[field].strip():
            raise ValueError(f'missing {field}')
    if task.get('state') != 'READY':
        raise ValueError('task not READY')
    for field in ('dependencies', 'files'):
        if not isinstance(task.get(field), list) or (field == 'files' and not task[field]):
            raise ValueError(f'invalid {field}')
    if any(not isinstance(x, dict) or not x.get('id') or x.get('state') != 'DONE' for x in task['dependencies']):
        raise ValueError('dependency not DONE')
    for path in task['files']:
        if not isinstance(path, str) or not path or PurePosixPath(path).is_absolute() or any(x in ('.', '..', '') for x in path.split('/')):
            raise ValueError(f'invalid path: {path}')
        if reservations.get(path) != task['owner']:
            raise ValueError(f'file not reserved for owner: {path}')
        for other, owner in reservations.items():
            if owner != task['owner'] and (other == path or other.startswith(path + '/') or path.startswith(other + '/')):
                raise ValueError(f'conflicting reservation: {path}')


def guide_commands(root):
    """Check runnable bash examples and local script paths, without executing them."""
    base = root / 'docs/platform/agents'
    for page in base.rglob('*.md'):
        text = page.read_text()
        for block in re.findall(r'^```(?:bash|sh)\n(.*?)^```', text, re.M | re.S):
            for line in block.splitlines():
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                words = shlex.split(line)
                command = words[0]
                if not shutil.which(command):
                    raise ValueError(f'{page}: unavailable command {command}; declare prerequisite and correct example')
                for word in words[1:]:
                    if word.startswith('scripts/') and not (root / word).is_file():
                        raise ValueError(f'{page}: missing script {word}')
