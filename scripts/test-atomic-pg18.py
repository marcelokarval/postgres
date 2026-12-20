#!/usr/bin/env python3
"""Test the installer against an isolated, temporary generic PostgreSQL 18 cluster."""
import copy
import hashlib
import importlib.util
import json
import multiprocessing as mp
import os
import secrets
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import unittest

# Clear libpq defaults before any connection, including in spawned workers.
for key in list(os.environ):
    if key.startswith('PG'):
        del os.environ[key]

import psycopg

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('atomic', ROOT / 'scripts/ddl-atomic.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
SQL = 'CREATE TABLE public.atomic_effect (id integer PRIMARY KEY); INSERT INTO public.atomic_effect VALUES (1);'


def connect(port, password, database='postgres', name='atomic-test'):
    # Explicit host/hostaddr and credentials: no external destination is accepted.
    return psycopg.connect(host='127.0.0.1', hostaddr='127.0.0.1', port=port,
                           dbname=database, user='atomic_lab', password=password, application_name=name,
                           autocommit=True, connect_timeout=5, sslmode='disable', gssencmode='disable')


def worker(port, password, database, manifest, queue, name):
    try:
        all_plan, selected, content = a.prepare(manifest, ['base'], 'base')
        with connect(port, password, database, name) as conn:
            a.install(conn, manifest, ['base'], 'base', all_plan, selected, content)
        queue.put(None)
    except Exception as exc:
        queue.put(type(exc).__name__)


class AtomicPG18(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='atomic-pg18-')
        cls.data = Path(cls.temp.name) / 'data'
        cls.log = Path(cls.temp.name) / 'postgres.log'
        cls.started = False
        cls.fixture = None
        cls.env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
        try:
            cls.password = secrets.token_urlsafe(32)
            pwfile = Path(cls.temp.name) / 'password'
            fd = os.open(pwfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as f:
                f.write(cls.password + '\n')
            subprocess.run(['initdb', '-D', str(cls.data), '-U', 'atomic_lab',
                            '--auth-local=reject', '--auth-host=scram-sha-256',
                            '--pwfile', str(pwfile), '--no-locale', '--encoding=UTF8'],
                           env=cls.env, check=True, capture_output=True)
            pwfile.unlink()
            (cls.data / 'pg_hba.conf').write_text('host all all 127.0.0.1/32 scram-sha-256\n')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                cls.port = sock.getsockname()[1]
            options = f'-c listen_addresses=127.0.0.1 -c port={cls.port} -c unix_socket_directories= -c max_connections=20'
            subprocess.run(['pg_ctl', '-D', str(cls.data), '-l', str(cls.log), '-o', options, '-w', 'start'], env=cls.env, check=True, capture_output=True)
            cls.started = True
            with connect(cls.port, cls.password) as conn:
                version = conn.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]
                if version // 10000 != 18:
                    raise RuntimeError(f'PostgreSQL 18 necessário; versão detectada: {version}')
                conn.execute('CREATE DATABASE rollback_lab')
                conn.execute('CREATE DATABASE concurrent_lab')
            cls.fixture = tempfile.TemporaryDirectory(prefix='atomic-test-', dir=ROOT / 'database/ddl')
            file = Path(cls.fixture.name) / 'effect.sql'
            file.write_text(SQL)
            path = file.relative_to(ROOT).as_posix()
            original = json.loads((ROOT / 'database/ddl/manifest.json').read_text())
            package = copy.deepcopy(original['packages'][0])
            package['files'] = [package['files'][0], {'path': path, 'sha256': hashlib.sha256(SQL.encode()).hexdigest(), 'depends_on': [a.BOOT], 'transaction': 'transactional', 'capabilities': ['postgresql-18']}]
            cls.manifest = {'manifest_version': 1, 'tracking_schema': 'base', 'packages': [package]}
            cls.path = path
            cls.checksum = package['files'][1]['sha256']
        except BaseException:
            cls.cleanup()
            raise

    @classmethod
    def cleanup(cls):
        if cls.started:
            subprocess.run(['pg_ctl', '-D', str(cls.data), '-m', 'immediate', '-w', 'stop'], env=cls.env, check=True, capture_output=True)
            cls.started = False
        if cls.fixture:
            cls.fixture.cleanup()
        cls.temp.cleanup()

    @classmethod
    def tearDownClass(cls):
        cls.cleanup()

    def install(self, conn):
        plan, selected, content = a.prepare(self.manifest, ['base'], 'base')
        return a.install(conn, self.manifest, ['base'], 'base', plan, selected, content)

    def check_success(self, conn, attempts):
        self.assertEqual(conn.execute('SELECT * FROM public.atomic_effect').fetchall(), [(1,)])
        atomic = conn.execute('SELECT package_id, path, checksum FROM base.ddl_atomic_applied ORDER BY path').fetchall()
        legacy = conn.execute("SELECT package_name, filename, checksum, status FROM base.ddl_migrations ORDER BY filename").fetchall()
        expected = [(pid, entry['path'], entry['sha256']) for pid, entry in a.prepare(self.manifest, ['base'], 'base')[1]]
        self.assertEqual(atomic, sorted(expected, key=lambda row: row[1]))
        self.assertEqual(legacy, sorted([(Path(path).parent.name, Path(path).name, checksum, 'applied') for _, path, checksum in expected], key=lambda row: row[1]))
        self.assertEqual(conn.execute('SELECT package_id, path, checksum, error FROM base.ddl_atomic_attempts').fetchall(), attempts)

    def test_rollback_and_reapply(self):
        with connect(self.port, self.password, 'rollback_lab') as conn:
            # Bootstrap alone, then fail the applied-ledger insert after the DDL and legacy insert.
            plan, selected, content = a.prepare(self.manifest, ['base'], 'base')
            a.install(conn, self.manifest, ['base'], 'base', plan, selected[:1], content)
            conn.execute("CREATE FUNCTION base.reject_atomic() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'injected before commit'; END $$")
            conn.execute('CREATE TRIGGER reject_atomic BEFORE INSERT ON base.ddl_atomic_applied FOR EACH ROW EXECUTE FUNCTION base.reject_atomic()')
            with self.assertRaises(psycopg.Error):
                self.install(conn)
            self.assertIsNone(conn.execute("SELECT to_regclass('public.atomic_effect')").fetchone()[0])
            self.assertEqual(conn.execute('SELECT count(*) FROM base.ddl_atomic_applied WHERE path = %s', (self.path,)).fetchone()[0], 0)
            self.assertEqual(conn.execute('SELECT count(*) FROM base.ddl_migrations WHERE filename = %s', (Path(self.path).name,)).fetchone()[0], 0)
            attempt = [('base', self.path, self.checksum, 'apply failed')]
            self.assertEqual(conn.execute('SELECT package_id, path, checksum, error FROM base.ddl_atomic_attempts').fetchall(), attempt)
            conn.execute('DROP TRIGGER reject_atomic ON base.ddl_atomic_applied')
            self.install(conn)
            self.check_success(conn, attempt)
            self.install(conn)
            self.check_success(conn, attempt)

    def test_concurrent_installers(self):
        ctx = mp.get_context('spawn')
        queue = ctx.Queue()
        processes = []
        with connect(self.port, self.password, 'concurrent_lab', 'coordinator') as conn:
            conn.execute('SELECT pg_advisory_lock(%s)', (a.LOCK_KEY,))
            try:
                for n in range(2):
                    p = ctx.Process(target=worker, args=(self.port, self.password, 'concurrent_lab', self.manifest, queue, f'atomic-worker-{n}'))
                    p.start()
                    processes.append(p)
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    count = conn.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND application_name LIKE 'atomic-worker-%' AND query LIKE '%pg_try_advisory_lock%'").fetchone()[0]
                    if count == 2:
                        break
                    time.sleep(0.05)
                else:
                    self.fail('ambos os instaladores não chegaram ao cluster')
                conn.execute('SELECT pg_advisory_unlock(%s)', (a.LOCK_KEY,))
                for p in processes:
                    p.join(30)
                    self.assertFalse(p.is_alive(), 'instalador não terminou')
                    self.assertEqual(p.exitcode, 0)
                self.assertEqual([queue.get(timeout=2) for _ in processes], [None, None])
                self.check_success(conn, [])
                self.install(conn)
                self.check_success(conn, [])
            finally:
                conn.execute('SELECT pg_advisory_unlock(%s)', (a.LOCK_KEY,))
                for p in processes:
                    if p.is_alive():
                        p.terminate()
                        p.join()
                queue.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
