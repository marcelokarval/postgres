#!/usr/bin/env python3
"""Exercise the lab guard only against a cluster started by this test."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / 'scripts/ddl-lab-guard.py'
PORT = 54318  # The guard deliberately accepts only this endpoint.


class LabLifecycle(unittest.TestCase):
    def test_lifecycle(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
        self.enterContext(mock.patch.dict(os.environ, env, clear=True))
        with tempfile.TemporaryDirectory(prefix='lab-lifecycle-') as tmp:
            directory = Path(tmp)
            data = directory / 'data'
            password = secrets.token_urlsafe(32)
            pwfile = directory / 'password'
            fd = os.open(pwfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as f:
                f.write(password + '\n')
            subprocess.run(['initdb', '-D', str(data), '-U', 'lab_owner',
                            '--auth-local=reject', '--auth-host=scram-sha-256',
                            '--pwfile', str(pwfile), '--no-locale', '--encoding=UTF8'],
                           env=env, check=True, capture_output=True)
            pwfile.unlink()
            (data / 'pg_hba.conf').write_text('host all all 127.0.0.1/32 scram-sha-256\n')
            # Refuse an occupied endpoint; never connect to or stop a pre-existing server.
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', PORT))
            started = False
            try:
                subprocess.run(['pg_ctl', '-D', str(data), '-l', str(directory / 'server.log'),
                                '-o', f'-c listen_addresses=127.0.0.1 -c port={PORT} -c unix_socket_directories=',
                                '-w', 'start'], env=env, check=True, capture_output=True)
                started = True
                def connect(db='postgres'):
                    return psycopg.connect(host='127.0.0.1', hostaddr='127.0.0.1', port=PORT,
                                           user='lab_owner', password=password, dbname=db,
                                           autocommit=True, connect_timeout=5, sslmode='disable', gssencmode='disable')
                lab_id = secrets.token_hex(8)
                admin, target = f'pg18_guard_base_{lab_id}', f'pg18_lab_base_{lab_id}'
                marker = f'ddl-lab:base:{lab_id}'
                with connect() as conn:
                    version = conn.execute("SELECT current_setting('server_version_num')::int, current_setting('server_version')").fetchone()
                    self.assertEqual(version[0] // 10000, 18)
                    print(f"PostgreSQL {version[1]} (server_version_num={version[0]})", flush=True)
                    for name in (admin, target):
                        conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(admin), sql.Literal(marker + ':guard')))
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(target), sql.Literal(marker + ':target')))
                # The package may omit psql. This narrow adapter implements only the guard's
                # fixed invocation and splits its known DO / DROP / CREATE / COMMENT statements.
                adapter = directory / 'psql'
                adapter.write_text(f'''#!{sys.executable}\nimport os, sys\nsys.path[:0] = {sys.path!r}\nimport psycopg\nargs = sys.argv[1:]\nif args[:8] != ['-X', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', '54318', '-U'] or len(args) != 11 or args[9] != '-d':\n    sys.exit(2)\ntry:\n    with psycopg.connect(host='127.0.0.1', hostaddr='127.0.0.1', port=54318, user=args[8], dbname=args[10], password=os.environ['PGPASSWORD'], autocommit=True, connect_timeout=5, sslmode='disable', gssencmode='disable') as conn:\n        source = sys.stdin.read()\n        guard, sep, rest = source.partition('END $$;')\n        if not sep or not guard.startswith('\\nDO $$ BEGIN'):\n            raise ValueError('unexpected guard SQL')\n        conn.execute(guard + sep)\n        for statement in rest.split(';'):\n            if statement.strip():\n                conn.execute(statement)\nexcept Exception as exc:\n    print(type(exc).__name__, file=sys.stderr)\n    sys.exit(1)\n''')
                adapter.chmod(0o700)
                guard_env = {'PATH': str(directory) + ':' + env.get('PATH', '/usr/bin:/bin'),
                             'PGHOST': '127.0.0.1', 'PGPORT': str(PORT), 'PGUSER': 'lab_owner', 'PGPASSWORD': password}
                def guard(action, reset=True):
                    args = [sys.executable, str(GUARD), '--kind', 'base', '--id', lab_id, '--action', action]
                    if reset:
                        args.append('--reset')
                    return subprocess.run(args, env=guard_env, capture_output=True, text=True)
                with connect(target) as conn:
                    conn.execute('CREATE TABLE public.sentinel (id integer)')
                self.assertNotEqual(guard('reset', False).returncode, 0)
                with connect() as conn:
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(target), sql.Literal('incorrect')))
                self.assertNotEqual(guard('reset').returncode, 0)
                with connect(target) as conn:
                    self.assertIsNotNone(conn.execute("SELECT to_regclass('public.sentinel')").fetchone()[0])
                with connect() as conn:
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(target), sql.Literal(marker + ':target')))
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(admin), sql.Literal('incorrect')))
                self.assertNotEqual(guard('cleanup').returncode, 0)
                with connect() as conn:
                    conn.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(admin), sql.Literal(marker + ':guard')))
                active = connect(target)
                try:
                    self.assertNotEqual(guard('reset').returncode, 0)
                    self.assertIsNotNone(active.execute("SELECT to_regclass('public.sentinel')").fetchone()[0])
                finally:
                    active.close()
                result = guard('reset')
                self.assertEqual(result.returncode, 0, result.stderr)
                with connect(target) as conn:
                    self.assertIsNone(conn.execute("SELECT to_regclass('public.sentinel')").fetchone()[0])
                with connect() as conn:
                    self.assertEqual(conn.execute("SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname = %s", (target,)).fetchone()[0], marker + ':target')
                result = guard('cleanup')
                self.assertEqual(result.returncode, 0, result.stderr)
                with connect() as conn:
                    self.assertEqual(conn.execute('SELECT count(*) FROM pg_database WHERE datname = %s', (target,)).fetchone()[0], 0)
                    self.assertEqual(conn.execute('SELECT count(*) FROM pg_database WHERE datname = %s', (admin,)).fetchone()[0], 1)
                self.assertNotEqual(guard('cleanup').returncode, 0)
            finally:
                if started:
                    subprocess.run(['pg_ctl', '-D', str(data), '-m', 'immediate', '-w', 'stop'], env=env, check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
