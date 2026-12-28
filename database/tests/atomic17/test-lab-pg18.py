#!/usr/bin/env python3
"""Exercise the real lab guard and the complete base manifest in an owned PG18 cluster."""
import importlib.util
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

if sys.flags.optimize:
    raise SystemExit('Python optimization disables proof assertions')

for key in list(os.environ):
    if key.startswith('PG'):
        del os.environ[key]

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('atomic', ROOT / 'scripts/ddl-atomic.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
PORT = 54318  # The guard intentionally accepts only this endpoint.
USER = 'atomic17_lab'
ENV = {k: v for k, v in os.environ.items() if not k.startswith('PG')}


def main():
    with tempfile.TemporaryDirectory(prefix='ddl-pg18-proof-') as temp:
        root = Path(temp)
        data = root / 'cluster'
        password = secrets.token_urlsafe(32)
        pwfile = root / 'password'
        fd = os.open(pwfile, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write(password + '\n')
        started = False
        try:
            subprocess.run(['initdb', '-D', str(data), '-U', USER, '--auth-local=reject',
                            '--auth-host=scram-sha-256', '--pwfile', str(pwfile),
                            '--no-locale', '--encoding=UTF8'], env=ENV, check=True, capture_output=True)
            pwfile.unlink()
            (data / 'pg_hba.conf').write_text('host all all 127.0.0.1/32 scram-sha-256\n')
            options = f'-c listen_addresses=127.0.0.1 -c port={PORT} -c unix_socket_directories='
            subprocess.run(['pg_ctl', '-D', str(data), '-l', str(root / 'log'), '-o', options,
                            '-w', 'start'], env=ENV, check=True, capture_output=True)
            started = True
            def connect(db='postgres'):
                return psycopg.connect(host='127.0.0.1', hostaddr='127.0.0.1', port=PORT,
                    user=USER, password=password, dbname=db, autocommit=True,
                    sslmode='disable', gssencmode='disable', connect_timeout=5)
            with connect() as admin:
                version = admin.execute("select current_setting('server_version_num')::int").fetchone()[0]
                assert version // 10000 == 18, f'PostgreSQL 18 required, got {version}'
                domain_proof = ROOT / 'database/tests/domain17/proof.sql'
                if not domain_proof.is_file():
                    raise RuntimeError('missing database/tests/domain17/proof.sql')
                admin.execute('CREATE DATABASE domain17_lab')
                domain_env = dict(ENV, PGPASSWORD=password)
                domain_cmd = ['psql', '-X', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1',
                              '-p', str(PORT), '-U', USER, '-d', 'domain17_lab']
                for variables, message in (
                    ([], b'Refusing: pass -v domain17_disposable=yes for an isolated disposable cluster'),
                    (['-v', 'domain17_disposable=no'], b'Refusing: domain17_disposable must equal yes'),
                ):
                    result = subprocess.run(domain_cmd + variables + ['-f', str(domain_proof)],
                                            env=domain_env, capture_output=True)
                    assert result.returncode == 3, f'domain proof refusal returned {result.returncode}, expected 3'
                    assert message in result.stderr, 'domain proof refusal had an unexpected error'
                subprocess.run(domain_cmd + ['-v', 'domain17_disposable=yes', '-f', str(domain_proof)],
                               env=domain_env, check=True)
                print('PASS domain17 in a separate disposable database', flush=True)
                ids = [secrets.token_hex(8), secrets.token_hex(8)]
                assert ids[0] != ids[1]
                manifest = json.loads((ROOT / 'database/ddl/manifest.json').read_text())
                plan, selected, content = a.prepare(manifest, ['base'], 'base')
                expected = sorted((pid, e['path'], e['sha256']) for pid, e in selected)
                for lab_id in ids:
                    (root / lab_id).mkdir()
                    guard = f'pg18_guard_base_{lab_id}'
                    target = f'pg18_lab_base_{lab_id}'
                    marker = f'ddl-lab:base:{lab_id}'
                    for db in (guard, target):
                        admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(db)))
                    admin.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(guard), sql.Literal(marker + ':guard')))
                    env = dict(ENV, PGHOST='127.0.0.1', PGPORT=str(PORT), PGUSER=USER, PGPASSWORD=password)
                    cmd = ['python3', str(ROOT / 'scripts/ddl-lab-guard.py'), '--kind', 'base', '--id', lab_id, '--action', 'reset', '--reset']
                    # Missing target marker must refuse before DROP; verify the database survives.
                    refused = subprocess.run(cmd, env=env, capture_output=True)
                    assert refused.returncode != 0, 'unmarked target was accepted'
                    assert b'lab identity or ownership mismatch' in refused.stderr, 'guard failed for an unexpected reason'
                    assert admin.execute('select count(*) from pg_database where datname=%s', (target,)).fetchone()[0] == 1
                    admin.execute(sql.SQL('COMMENT ON DATABASE {} IS {}').format(sql.Identifier(target), sql.Literal(marker + ':target')))
                    subprocess.run(cmd, env=env, check=True, capture_output=True)
                    with connect(target) as conn:
                        a.install(conn, manifest, ['base'], 'base', plan, selected, content)
                        actual = conn.execute('select package_id, path, checksum from base.ddl_atomic_applied order by 1,2,3').fetchall()
                        assert actual == expected, 'applied IDs, paths, or checksums differ from manifest'
                        # A trigger makes any repeated ledger insert fail, detecting unintended reapplication.
                        conn.execute("CREATE FUNCTION base.reject_reapply() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'unexpected reapply'; END $$")
                        conn.execute('CREATE TRIGGER reject_reapply BEFORE INSERT ON base.ddl_atomic_applied FOR EACH ROW EXECUTE FUNCTION base.reject_reapply()')
                        a.install(conn, manifest, ['base'], 'base', plan, selected, content)
                        assert conn.execute('select package_id, path, checksum from base.ddl_atomic_applied order by 1,2,3').fetchall() == expected
                    print(f'PASS isolated lab {lab_id}: guard refusal/reset, {len(expected)} manifest entries, reapply')
                assert len(list(root.glob('[0-9a-f]' * 16))) == 2
        finally:
            status = subprocess.run(['pg_ctl', '-D', str(data), 'status'], env=ENV, capture_output=True) if data.is_dir() else None
            if started or (status is not None and status.returncode == 0):
                subprocess.run(['pg_ctl', '-D', str(data), '-m', 'immediate', '-w', 'stop'], env=ENV, check=True, capture_output=True)


if __name__ == '__main__':
    main()
