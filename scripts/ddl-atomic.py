#!/usr/bin/env python3
"""Opt-in manifest installer. Dry-run is offline; apply requires psycopg 3."""
import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

history = load('ddl_history', ROOT / 'scripts/ddl-history.py')
planner = history.planner
LOCK_KEY = 53214087690123144
BOOT = 'database/ddl/base/0001_install_tracking.sql'


def prepare(manifest, targets, schema, root=ROOT):
    if schema != 'base' or schema != manifest.get('tracking_schema'):
        raise ValueError('schema de tracking incompatível')
    all_plan = planner.plan(manifest, root, [p['package_id'] for p in manifest['packages']])
    selected = planner.plan(manifest, root, targets)
    # Hold the exact validated bytes in memory, eliminating file changes after planning.
    content = {}
    for _, e in all_plan:
        data = (root / e['path']).read_bytes()
        if hashlib.sha256(data).hexdigest() != e['sha256']:
            raise ValueError('checksum divergente: ' + e['path'])
        content[e['path']] = data.decode('utf-8')
    identities = {}
    for _, entry in all_plan:
        path = Path(entry['path'])
        key = (path.parent.name, path.name)
        identities.setdefault(key, []).append(entry['path'])
    for _, entry in selected:
        path = Path(entry['path'])
        if len(identities[(path.parent.name, path.name)]) != 1:
            raise ValueError('identidade legada ambígua: ' + entry['path'])
    if not selected or selected[0][1]['path'] != BOOT:
        raise ValueError('plano deve iniciar pelo bootstrap base')
    return all_plan, selected, content


def read_state(conn, manifest, all_plan, targets, schema):
    # Catalog reads are never treated as absence on failure.
    row = conn.execute("SELECT to_regnamespace('base') IS NOT NULL, to_regclass('base.ddl_migrations') IS NOT NULL, to_regclass('base.ddl_atomic_meta') IS NOT NULL, to_regclass('base.ddl_atomic_applied') IS NOT NULL, to_regclass('base.ddl_atomic_attempts') IS NOT NULL").fetchone()
    namespace, legacy, meta, applied, attempts = row
    if any((meta, applied, attempts)) and not all((meta, applied, attempts)):
        raise ValueError('ledger atômico incompleto')
    if namespace and not legacy:
        raise ValueError('schema base preexistente sem tracking: bootstrap ambíguo')
    legacy_rows = []
    if legacy:
        legacy_rows = [dict(zip(('package_name', 'filename', 'checksum', 'status'), r)) for r in conn.execute('SELECT package_name, filename, checksum, status FROM base.ddl_migrations').fetchall()]
    _, mapped, old_attempts = history.validate(manifest, ROOT, targets, schema, {'ledger_version': 0, 'tracking_schema': schema, 'rows': legacy_rows})
    records = {}
    if legacy and BOOT not in mapped and not meta:
        raise ValueError('tracking legado sem bootstrap comprovado')
    if meta:
        expected = {
            'ddl_atomic_meta': [('version', 'integer', 'NO')],
            'ddl_atomic_applied': [('package_id', 'text', 'NO'), ('path', 'text', 'NO'), ('checksum', 'text', 'NO')],
            'ddl_atomic_attempts': [('id', 'bigint', 'NO'), ('package_id', 'text', 'NO'), ('path', 'text', 'NO'), ('checksum', 'text', 'NO'), ('error', 'text', 'NO'), ('attempted_at', 'timestamp with time zone', 'NO')],
        }
        for table, columns in expected.items():
            actual = conn.execute("SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_schema = 'base' AND table_name = %s ORDER BY ordinal_position", (table,)).fetchall()
            if actual != columns:
                raise ValueError('schema de ledger incompatível: ' + table)
        keys = conn.execute("SELECT c.relname, a.attname FROM pg_catalog.pg_constraint k JOIN pg_catalog.pg_class c ON c.oid = k.conrelid JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace JOIN pg_catalog.pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY(k.conkey) WHERE n.nspname = 'base' AND k.contype = 'p' AND c.relname IN ('ddl_atomic_meta','ddl_atomic_applied','ddl_atomic_attempts') ORDER BY c.relname, a.attname").fetchall()
        if keys != [('ddl_atomic_applied', 'path'), ('ddl_atomic_attempts', 'id'), ('ddl_atomic_meta', 'version')]:
            raise ValueError('chaves do ledger incompatíveis')
        version_rows = conn.execute('SELECT version FROM base.ddl_atomic_meta').fetchall()
        if version_rows != [(1,)]:
            raise ValueError('versão de ledger desconhecida ou inválida')
        entries = {e['path']: (pid, e) for pid, e in all_plan}
        for pid, path, checksum in conn.execute('SELECT package_id, path, checksum FROM base.ddl_atomic_applied').fetchall():
            if path in records or path not in entries or entries[path][0] != pid or entries[path][1]['sha256'] != checksum:
                raise ValueError('ledger atômico incompatível: ' + str(path))
            records[path] = pid
        # Read attempts too: broken/inaccessible tracking must fail closed.
        conn.execute('SELECT package_id, path, checksum, error FROM base.ddl_atomic_attempts LIMIT 1').fetchall()
    if meta and any(path not in mapped for path in records):
        raise ValueError('ledger atômico sem correspondência no legado')
    combined = dict(mapped)
    for path, pid in records.items():
        if path in combined and combined[path] != pid:
            raise ValueError('identidade histórica conflitante: ' + path)
        combined[path] = pid
    packages = {p['package_id']: p for p in manifest['packages']}
    for pid, e in all_plan:
        if e['path'] in combined:
            deps = e['depends_on'] + [f['path'] for d in packages[pid]['depends_on'] for f in packages[d]['files']]
            for dep in deps:
                if dep not in combined:
                    raise ValueError('dependência não aplicada: ' + e['path'] + ' -> ' + dep)
    if meta and BOOT not in combined:
        raise ValueError('ledger existente sem bootstrap aplicado')
    return legacy, meta, mapped, records, combined, old_attempts


def record_legacy(conn, path, checksum):
    file = Path(path)
    # Existing failed/skipped rows have already been checked against the full
    # manifest. The guard also prevents a concurrent drift from being overwritten.
    result = conn.execute("""INSERT INTO base.ddl_migrations (package_name, filename, checksum, status)
        VALUES (%s, %s, %s, 'applied')
        ON CONFLICT (package_name, filename) DO UPDATE SET status = 'applied',
        applied_at = now(), applied_by = current_user, error_message = NULL
        WHERE base.ddl_migrations.checksum = EXCLUDED.checksum
        RETURNING checksum""", (file.parent.name, file.name, checksum)).fetchone()
    if result != (checksum,):
        raise ValueError('conflito no ledger legado: ' + path)


def install(conn, manifest, targets, schema, all_plan, selected, content, timeout=10):
    deadline = time.monotonic() + timeout
    locked = False
    try:
        while not conn.execute('SELECT pg_try_advisory_lock(%s)', (LOCK_KEY,)).fetchone()[0]:
            if time.monotonic() >= deadline:
                raise TimeoutError('timeout aguardando lock do instalador')
            time.sleep(min(0.1, max(0, deadline - time.monotonic())))
        locked = True
        legacy, meta, mapped, records, combined, old_attempts = read_state(conn, manifest, all_plan, targets, schema)
        bypath = {e['path']: (pid, e) for pid, e in all_plan}
        # Bootstrap and its success record share the first transaction. Adoption of
        # proven legacy entries is also transactional and never re-executes them.
        if not meta:
            with conn.transaction():
                if not legacy:
                    conn.execute(content[BOOT], prepare=False)
                conn.execute('CREATE TABLE base.ddl_atomic_meta (version integer PRIMARY KEY CHECK (version = 1))')
                conn.execute('INSERT INTO base.ddl_atomic_meta VALUES (1)')
                conn.execute('CREATE TABLE base.ddl_atomic_applied (package_id text NOT NULL, path text PRIMARY KEY, checksum text NOT NULL)')
                conn.execute('CREATE TABLE base.ddl_atomic_attempts (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, package_id text NOT NULL, path text NOT NULL, checksum text NOT NULL, error text NOT NULL, attempted_at timestamptz NOT NULL DEFAULT now())')
                adopted = dict(mapped)
                if not legacy:
                    adopted[BOOT] = bypath[BOOT][0]
                if not legacy:
                    record_legacy(conn, BOOT, bypath[BOOT][1]['sha256'])
                for path, pid in adopted.items():
                    conn.execute('INSERT INTO base.ddl_atomic_applied (package_id, path, checksum) VALUES (%s, %s, %s)', (pid, path, bypath[path][1]['sha256']))
            records.update(adopted)
            combined.update(adopted)
        else:
            # A legacy writer must not be used concurrently; adopt newly seen rows.
            with conn.transaction():
                for path, pid in mapped.items():
                    if path not in records:
                        conn.execute('INSERT INTO base.ddl_atomic_applied (package_id, path, checksum) VALUES (%s, %s, %s)', (pid, path, bypath[path][1]['sha256']))
        for pid, entry in selected:
            path = entry['path']
            if path in combined:
                continue
            try:
                with conn.transaction():
                    conn.execute(content[path], prepare=False)
                    record_legacy(conn, path, entry['sha256'])
                    conn.execute('INSERT INTO base.ddl_atomic_applied (package_id, path, checksum) VALUES (%s, %s, %s)', (pid, path, entry['sha256']))
            except Exception:
                # Do not persist exception text: server errors can contain secrets.
                try:
                    with conn.transaction():
                        conn.execute('INSERT INTO base.ddl_atomic_attempts (package_id, path, checksum, error) VALUES (%s, %s, %s, %s)', (pid, path, entry['sha256'], 'apply failed'))
                except Exception as record_error:
                    raise RuntimeError('falha ao registrar tentativa; aplicação interrompida') from record_error
                raise
        return old_attempts
    finally:
        if locked:
            conn.execute('SELECT pg_advisory_unlock(%s)', (LOCK_KEY,))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--apply', action='store_true')
    p.add_argument('--package', action='append', required=True)
    p.add_argument('--manifest', type=Path, default=ROOT / 'database/ddl/manifest.json')
    p.add_argument('--schema', default='base')
    p.add_argument('--lock-timeout', type=float, default=10)
    args = p.parse_args(argv)
    try:
        if not 0 <= args.lock_timeout <= 3600:
            raise ValueError('timeout inválido')
        manifest = json.loads(args.manifest.read_text(), object_pairs_hook=history.unique_object)
        all_plan, selected, content = prepare(manifest, args.package, args.schema)
        if args.dry_run:
            for pid, e in selected:
                print(f"{pid} {e['path']} sha256={e['sha256']} transaction={e['transaction']}")
            return 0
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError('apply requer psycopg 3') from exc
        # libpq PG* environment, credentials never displayed by this program.
        with psycopg.connect(autocommit=True) as conn:
            attempts = install(conn, manifest, args.package, args.schema, all_plan, selected, content, args.lock_timeout)
        print(f'Apply concluído; tentativas legadas observadas: {len(attempts)}')
        return 0
    except Exception as exc:
        print(f'ERRO: {type(exc).__name__}; instalação interrompida', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
