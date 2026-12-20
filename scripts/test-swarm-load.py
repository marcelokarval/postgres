#!/usr/bin/env python3
"""Offline checks and disposable native PostgreSQL 18 load observation."""
import argparse
import concurrent.futures
import errno
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time

import yaml

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / 'scripts/swarm-profile.py'
KEYS = ('max_connections', 'superuser_reserved_connections', 'reserved_connections',
        'shared_buffers', 'work_mem', 'maintenance_work_mem', 'autovacuum_work_mem',
        'autovacuum_max_workers', 'max_parallel_workers_per_gather', 'log_min_messages',
        'log_min_error_statement', 'log_statement', 'log_duration')
CLIENTS = 25
ITERATIONS = 8
ROWS = 200000


def invoke(*args):
    return subprocess.run([sys.executable, str(GENERATOR), *args], capture_output=True, text=True)


def profile():
    valid = invoke('--profile', 'local')
    if valid.returncode:
        raise RuntimeError('geração do perfil local falhou')
    stack = yaml.safe_load(valid.stdout)
    service = stack['services']['postgres']
    command = service['command']
    options = {item.split('=', 1)[0]: item.split('=', 1)[1]
               for item in command if '=' in item}
    if any(key not in options for key in KEYS):
        raise RuntimeError('parâmetro gerado ausente')
    # The release arguments are deliberately fixed; no image is pulled or executed.
    base = ['--profile', 'release', '--image', 'registry.example/db@sha256:' + 'a' * 64]
    for name, value in [('memory-mib', 2048), ('shared-buffers-mib', 3072),
                        ('work-mem-mib', 2), ('maintenance-work-mem-mib', 64),
                        ('max-connections', 40), ('pool-connections', 25),
                        ('dedicated-connections', 5), ('admin-connections', 8),
                        ('parallel-workers-per-gather', 2), ('autovacuum-workers', 3),
                        ('overhead-mib', 512), ('margin-mib', 256), ('cpus', 2)]:
        base.extend(['--' + name, str(value)])
    invalid = invoke(*base)
    if invalid.returncode == 0 or invalid.stdout or 'shared_buffers' not in invalid.stderr:
        raise RuntimeError('configuração inválida não foi rejeitada corretamente')
    equal = base.copy()
    equal[equal.index('--shared-buffers-mib') + 1] = '2048'
    invalid_equal = invoke(*equal)
    if invalid_equal.returncode == 0 or invalid_equal.stdout or 'shared_buffers' not in invalid_equal.stderr:
        raise RuntimeError('buffers iguais ao limite não foram rejeitados')
    tag = base.copy()
    tag[tag.index('--shared-buffers-mib') + 1] = '256'
    tag[tag.index('--image') + 1] = 'registry.example/db:latest'
    invalid = invoke(*tag)
    if invalid.returncode == 0 or invalid.stdout or 'digest' not in invalid.stderr:
        raise RuntimeError('tag mutável não foi rejeitada corretamente')
    return options, service['deploy']['resources']['limits']['memory']


def pg_command(*args, **kwargs):
    result = subprocess.run(args, capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f'{Path(args[0]).name} falhou (código {result.returncode})')
    return result


def sample_pss(pid):
    # PSS accounts for shared pages proportionally across the cluster processes.
    parents = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            status = (entry / 'status').read_text()
            match = re.search(r'^PPid:\s+(\d+)', status, re.M)
            parents[int(entry.name)] = int(match.group(1))
        except (OSError, AttributeError):
            pass
    descendants = {pid}
    while True:
        found = {p for p, parent in parents.items() if parent in descendants} - descendants
        if not found:
            break
        descendants.update(found)
    total = 0
    for child in descendants:
        try:
            data = Path(f'/proc/{child}/smaps_rollup').read_text()
            match = re.search(r'^Pss:\s+(\d+) kB', data, re.M)
            if not match:
                raise RuntimeError('PSS indisponível')
            total += int(match.group(1))
        except OSError as exc:
            if exc.errno in (errno.ENOENT, errno.ESRCH) and child != pid:
                continue
            raise RuntimeError('falha ao medir PSS de processo PostgreSQL') from exc
    return total


def native(options, limit):
    import psycopg
    if not Path('/proc/self/smaps_rollup').exists():
        raise RuntimeError('medição PSS requer Linux /proc')
    version = pg_command('postgres', '--version').stdout.strip()
    if not re.search(r'\b18\.', version):
        raise RuntimeError('postgres no PATH não é versão 18')
    with tempfile.TemporaryDirectory(prefix='swarm-load-') as tmp:
        root = Path(tmp)
        data, logfile, pwfile = root / 'data', root / 'postgres.log', root / 'password'
        password = secrets.token_urlsafe(32)
        pwfile.write_text(password)
        pwfile.chmod(0o600)
        pg_command('initdb', '-D', str(data), '-U', 'swarm_test', '--auth-local=scram-sha-256',
                   '--auth-host=scram-sha-256', '--pwfile', str(pwfile), '--no-instructions')
        pwfile.unlink()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        # Only generated resource and logging options are portable to native PG.
        settings = [(key, options[key]) for key in KEYS]
        settings += [('listen_addresses', '127.0.0.1'), ('port', str(port)),
                     ('unix_socket_directories', '')]
        config = data / 'postgresql.conf'
        with config.open('a') as f:
            for key, value in settings:
                f.write("\n%s = '%s'" % (key, value.replace("'", "''")))
            f.write('\n')
        started = False
        try:
            try:
                pg_command('pg_ctl', '-D', str(data), '-l', str(logfile), '-w', 'start')
            except RuntimeError as exc:
                raise RuntimeError(str(exc) + ': ' + logfile.read_text(errors='replace')[-2000:]) from exc
            started = True
            pid = int((data / 'postmaster.pid').read_text().splitlines()[0])
            conninfo = dict(host='127.0.0.1', hostaddr='127.0.0.1', port=port, user='swarm_test', password=password,
                            dbname='postgres', connect_timeout=5)
            with psycopg.connect(**conninfo, autocommit=True) as conn:
                with conn.cursor() as cur:
                    cur.execute('SELECT current_setting(%s) FROM pg_settings WHERE name = %s', ('server_version_num', 'server_version_num'))
                    if not 180000 <= int(cur.fetchone()[0]) < 190000:
                        raise RuntimeError('servidor não é PG18')
                    for key, expected in settings[:len(KEYS)]:
                        cur.execute('SELECT setting, unit FROM pg_settings WHERE name = %s', (key,))
                        actual, unit = cur.fetchone()
                        # Compare via PostgreSQL's own parser and normalized units.
                        cur.execute('SELECT pg_size_bytes(%s)', (expected,)) if key in ('shared_buffers', 'work_mem', 'maintenance_work_mem', 'autovacuum_work_mem') else None
                        if key in ('shared_buffers', 'work_mem', 'maintenance_work_mem', 'autovacuum_work_mem'):
                            expected_bytes = cur.fetchone()[0]
                            multiplier = {'8kB': 8192, 'kB': 1024, 'MB': 1048576, None: 1}[unit]
                            if int(actual) * multiplier != expected_bytes:
                                raise RuntimeError(f'configuração divergente: {key}')
                        elif actual != expected:
                            raise RuntimeError(f'configuração divergente: {key} ({actual})')
                    cur.execute('SELECT pg_postmaster_start_time()')
                    start_time = cur.fetchone()[0]
                    cur.execute('CREATE TABLE load_data AS SELECT i AS id, i %% 1000 AS bucket, repeat(md5(i::text), 2) AS payload FROM generate_series(1, %s) i', (ROWS,))
                    cur.execute('ANALYZE load_data')
            peak = [0]
            monitor_errors = []
            stop = threading.Event()
            def monitor():
                while not stop.is_set():
                    try:
                        peak[0] = max(peak[0], sample_pss(pid))
                    except Exception as exc:
                        monitor_errors.append(str(exc))
                        return
                    stop.wait(.1)
            thread = threading.Thread(target=monitor)
            thread.start()
            barrier = threading.Barrier(CLIENTS, timeout=30)
            def worker(_):
                with psycopg.connect(**conninfo, autocommit=True) as conn:
                    with conn.cursor() as cur:
                        cur.execute('SET min_parallel_table_scan_size = 0')
                        cur.execute('SET parallel_setup_cost = 0')
                        cur.execute('SET parallel_tuple_cost = 0')
                        barrier.wait()
                        cur.execute('EXPLAIN (ANALYZE, FORMAT JSON) SELECT bucket, sum(id) FROM load_data GROUP BY bucket')
                        plan = cur.fetchone()[0][0]['Plan']
                        def workers(node):
                            return (node.get('Workers Planned', 0), node.get('Workers Launched', 0),
                                    [workers(x) for x in node.get('Plans', [])])
                        parallel = workers(plan)
                        for _ in range(ITERATIONS):
                            cur.execute('SELECT bucket, sum(id) FROM load_data GROUP BY bucket')
                            if len(cur.fetchall()) != 1000:
                                raise RuntimeError('resultado inesperado da carga')
                        return parallel
            errors = []
            plans = []
            begin = time.monotonic()
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=CLIENTS) as pool:
                    futures = [pool.submit(worker, i) for i in range(CLIENTS)]
                    for future in concurrent.futures.as_completed(futures):
                        try:
                            plans.append(future.result())
                        except Exception as exc:
                            errors.append(type(exc).__name__)
            finally:
                stop.set()
                thread.join()
            elapsed = time.monotonic() - begin
            with psycopg.connect(**conninfo, autocommit=True) as conn:
                with conn.cursor() as cur:
                    cur.execute('SELECT pg_postmaster_start_time()')
                    same_start = cur.fetchone()[0] == start_time
                    cur.execute('SELECT 1')
                    healthy = cur.fetchone()[0] == 1
            log = logfile.read_text(errors='replace')
            log_errors = len(re.findall(r'\b(?:ERROR|FATAL|PANIC):', log))
            def gather(node):
                return [(node[0], node[1])] + [pair for child in node[2] for pair in gather(child)]
            pairs = [pair for plan in plans for pair in gather(plan)]
            planned = sum(1 for planned_workers, _ in pairs if planned_workers > 0)
            launched = sum(1 for _, launched_workers in pairs if launched_workers > 0)
            result = {'mode': 'native-local-not-T2', 'postgres': version, 'clients': CLIENTS,
                      'iterations_per_client': ITERATIONS, 'rows': ROWS, 'seconds': round(elapsed, 2),
                      'peak_pss_mib': round(peak[0] / 1024, 2), 'declared_limit': limit,
                      'memory_limit_enforced': False, 'plans': plans, 'plans_with_workers_planned': planned, 'plans_with_workers_launched': launched,
                      'client_errors': errors, 'server_error_lines': log_errors,
                      'postmaster_start_unchanged': same_start, 'observed_restarts': 0 if same_start else 'at_least_one', 'healthcheck_sql': healthy,
                      'measurement_errors': monitor_errors}
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            if errors or log_errors or not same_start or not healthy or monitor_errors or not peak[0]:
                raise RuntimeError('ensaio encontrou falha')
        finally:
            if started or subprocess.run(['pg_ctl', '-D', str(data), 'status'], capture_output=True).returncode == 0:
                pg_command('pg_ctl', '-D', str(data), '-m', 'immediate', '-w', 'stop')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true', help='somente validação T0, sem iniciar PostgreSQL')
    args = parser.parse_args()
    try:
        options, limit = profile()
        print('T0: perfil local gerado; excesso de buffers e tag mutável rejeitados', flush=True)
        if not args.offline:
            # libpq and PostgreSQL utilities consult PG* variables (including
            # service files, hostaddr and connection options). No inherited
            # connection configuration should influence this private cluster.
            for key in tuple(os.environ):
                if key.startswith('PG'):
                    del os.environ[key]
            native(options, limit)
    except (RuntimeError, OSError, ValueError, ImportError, yaml.YAMLError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
