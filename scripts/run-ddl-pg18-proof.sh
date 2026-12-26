#!/usr/bin/env bash
# PostgreSQL 18 disposable CI proof; never accepts a connection target.
set -euo pipefail
if (($#)); then
  echo 'Usage: scripts/run-ddl-pg18-proof.sh (no arguments)' >&2
  exit 2
fi
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
for var in ${!PG@}; do unset "$var"; done
unset DATABASE_URL PYTHONOPTIMIZE
for cmd in python3 initdb pg_ctl psql; do
  command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd" >&2; exit 1; }
done
if [[ $(id -u) == 0 ]]; then echo 'Run as a non-root user.' >&2; exit 1; fi
python3 -c 'import psycopg' || { echo 'psycopg 3 is required' >&2; exit 1; }
python3 scripts/test-atomic-pg18.py
python3 database/tests/atomic17/test-lab-pg18.py
