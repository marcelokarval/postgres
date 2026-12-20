#!/usr/bin/env python3
"""Render an offline Swarm stack from the repository's Portainer stack."""
import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docker/postgres18.portainer.stack.yml'
# Require an explicit registry and a lower-case repository path. This intentionally
# excludes IPv6 literals and other reference forms outside this supported subset.
REFERENCE = re.compile(
    r'^(?P<host>[a-z0-9.-]+)(?::(?P<port>[0-9]+))?/'
    r'(?P<path>[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*'
    r'(?:/[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*)*)'
    r'(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?@sha256:[0-9a-f]{64}$'
)
HOST_LABEL = re.compile(r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$')


def valid_reference(image):
    match = REFERENCE.fullmatch(image or '')
    if not match:
        return False
    host = match['host']
    port = match['port']
    return (len(host) <= 253 and all(HOST_LABEL.fullmatch(label) for label in host.split('.'))
            and (port is None or (len(port) <= 5 and 1 <= int(port) <= 65535)))
# Values are illustrative development limits, not a production recommendation.
LOCAL = dict(memory_mib=2048, shared_buffers_mib=256, work_mem_mib=2,
             maintenance_work_mem_mib=64, max_connections=40, pool_connections=25,
             dedicated_connections=5, admin_connections=8, parallel_workers_per_gather=2,
             autovacuum_workers=3, overhead_mib=512, margin_mib=256, cpus='2.5')


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile', choices=('local', 'release'), required=True)
    p.add_argument('--image', help='Release image reference pinned to sha256 digest')
    for name in LOCAL:
        p.add_argument('--' + name.replace('_', '-'), type=str if name == 'cpus' else int)
    return p


def render(args):
    values = {}
    for key, default in LOCAL.items():
        value = getattr(args, key)
        if value is None and args.profile == 'release':
            raise ValueError(f'release exige --{key.replace("_", "-")}')
        values[key] = default if value is None else value
    v = values
    if args.profile == 'release' and not valid_reference(args.image):
        raise ValueError('release exige imagem por digest sha256 imutável')
    if args.profile == 'local' and args.image:
        raise ValueError('--image é exclusivo do release')
    for key in LOCAL:
        if key != 'cpus' and v[key] <= 0:
            raise ValueError(f'{key} deve ser positivo')
    try:
        cpu = float(v['cpus'])
    except ValueError:
        raise ValueError('cpus inválido') from None
    if not 0 < cpu <= 1024 or not re.fullmatch(r'\d+(?:\.\d{1,3})?', v['cpus']):
        raise ValueError('cpus deve ser positivo e ter no máximo três casas decimais')
    if not 10 <= v['max_connections'] <= 262143:
        raise ValueError('max_connections fora dos limites do PostgreSQL')
    if v['parallel_workers_per_gather'] > 1024 or v['autovacuum_workers'] > 262143:
        raise ValueError('workers fora dos limites do PostgreSQL')
    if v['admin_connections'] < 2 or v['admin_connections'] >= v['max_connections']:
        raise ValueError('reserva administrativa inválida')
    if v['pool_connections'] + v['dedicated_connections'] + v['admin_connections'] > v['max_connections']:
        raise ValueError('pools, conexões dedicadas e reserva excedem max_connections')
    if v['shared_buffers_mib'] >= v['memory_mib']:
        raise ValueError('shared_buffers deve ser menor que o limite de memória')
    # One work_mem operation per connection and parallel worker; extra operations,
    # processes and extension allocations must be accounted for in overhead.
    budget = (v['shared_buffers_mib'] + v['max_connections'] * v['work_mem_mib'] *
              (1 + v['parallel_workers_per_gather']) +
              v['autovacuum_workers'] * v['maintenance_work_mem_mib'] +
              v['overhead_mib'] + v['margin_mib'])
    if budget > v['memory_mib']:
        raise ValueError(f'orçamento estimado {budget} MiB excede o limite {v["memory_mib"]} MiB')
    for key in ('memory_mib', 'shared_buffers_mib', 'work_mem_mib', 'maintenance_work_mem_mib'):
        if v[key] > 2097151:
            raise ValueError(f'{key} excede limite suportado pelo gerador')
    stack = yaml.safe_load(SOURCE.read_text(encoding='utf-8'))
    service = stack['services']['postgres']
    if args.profile == 'release':
        service['image'] = args.image
    options = {
        'max_connections': v['max_connections'],
        'superuser_reserved_connections': 1,
        'reserved_connections': v['admin_connections'] - 1,
        'shared_buffers': f'{v["shared_buffers_mib"]}MB',
        'work_mem': f'{v["work_mem_mib"]}MB',
        'maintenance_work_mem': f'{v["maintenance_work_mem_mib"]}MB',
        'autovacuum_work_mem': f'{v["maintenance_work_mem_mib"]}MB',
        'autovacuum_max_workers': v['autovacuum_workers'],
        'max_parallel_workers_per_gather': v['parallel_workers_per_gather'],
        'log_min_messages': 'warning',
        'log_min_error_statement': 'panic',
        'log_statement': 'none',
        'log_duration': 'on',
    }
    command = service['command']
    for key, value in options.items():
        entry = f'{key}={value}'
        index = next((i for i, item in enumerate(command) if item.startswith(key + '=')), None)
        if index is None:
            command.extend(['-c', entry])
        else:
            command[index] = entry
    service['deploy']['resources']['limits'] = {'cpus': v['cpus'], 'memory': f'{v["memory_mib"]}M'}
    return yaml.safe_dump(stack, sort_keys=False, allow_unicode=True)


def main():
    try:
        print(render(parser().parse_args()), end='')
    except (ValueError, OSError, yaml.YAMLError, KeyError, TypeError) as exc:
        print(f'perfil inválido: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
