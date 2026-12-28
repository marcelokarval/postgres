#!/usr/bin/env python3
"""Guard reset/cleanup of explicitly provisioned, marked disposable labs."""
import argparse
import os
import re
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--kind', choices=('base', 'prop4you'), required=True)
    parser.add_argument('--id', required=True)
    parser.add_argument('--action', choices=('reset', 'cleanup'), required=True)
    parser.add_argument('--reset', action='store_true')
    args = parser.parse_args()
    if not args.reset or not re.fullmatch(r'[a-f0-9]{16}', args.id):
        parser.error('explicit --reset and a 16-character lowercase hex lab ID are required')
    user = os.environ.get('PGUSER', '')
    if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}', user) or not os.environ.get('PGPASSWORD'):
        parser.error('PGUSER and PGPASSWORD are required')
    if os.environ.get('PGHOST') != '127.0.0.1' or os.environ.get('PGPORT') != '54318':
        parser.error('only the designated local endpoint is supported')
    # No inherited libpq routing or session configuration can change the target.
    env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'PGPASSWORD': os.environ['PGPASSWORD']}
    admin = f'pg18_guard_{args.kind}_{args.id}'
    target = f'pg18_lab_{args.kind}_{args.id}'
    marker = f'ddl-lab:{args.kind}:{args.id}'
    create_privilege = "OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = current_user AND (rolcreatedb OR rolsuper))" if args.action == 'reset' else ''
    sql = f"""
DO $$ BEGIN
  IF current_database() <> '{admin}' OR inet_server_addr() IS DISTINCT FROM '127.0.0.1'::inet
     {create_privilege}
     OR NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = current_database()
                    AND pg_get_userbyid(datdba) = current_user
                    AND shobj_description(oid, 'pg_database') = '{marker}:guard')
     OR NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = '{target}'
                    AND pg_get_userbyid(datdba) = current_user
                    AND shobj_description(oid, 'pg_database') = '{marker}:target')
  THEN RAISE EXCEPTION 'lab identity or ownership mismatch'; END IF;
END $$;
DROP DATABASE {target};
"""
    if args.action == 'reset':
        sql += f"CREATE DATABASE {target};\nCOMMENT ON DATABASE {target} IS '{marker}:target';\n"
    result = subprocess.run(['psql', '-X', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', '54318', '-U', user, '-d', admin], input=sql, text=True, env=env)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
