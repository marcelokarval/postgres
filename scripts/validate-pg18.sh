#!/usr/bin/env bash
# shellcheck shell=bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${ROOT_DIR}/tmp/pg18-validation"
IMAGE_TAG="pg-docker-test:18"
RUN_NIX_BUILDS=true
RUN_DOCKER_BUILD=true
RUN_DOCKER_TEST=true
PHASE=all
SEED_DIR=

usage() {
  cat <<'EOF'
Usage: scripts/validate-pg18.sh [options]

Runs the first real PostgreSQL 18 validation pass for this fork.

Options:
  --phase PHASE          Run all, sources, full, slim, checks, checks-extensions,
                         checks-pgmq, checks-postgis, checks-packages, or checks-legacy-upgrades (default: all)
  --log-dir PATH         Directory for logs and summary output
  --image-tag TAG        Docker image tag to use for Dockerfile-18 (default: pg-docker-test:18)
  --skip-nix-builds      Skip all nix build steps
  --skip-docker-build    Skip docker build for Dockerfile-18
  --skip-docker-test     Skip nix docker-image-test-pg18 harness

Environment:
  PG18_DOCKER_NIX_SEED=1  Reuse an existing local slim closure in the Docker build
  PG18_DOCKER_SEED_EXPORT_DIR  Export the built slim closure to this directory
  PG18_DOCKER_SEED_DIR and PG18_DOCKER_SEED_SHA256  Require and verify an exported closure
  -h, --help             Show this help

Examples:
  scripts/validate-pg18.sh
  scripts/validate-pg18.sh --skip-docker-test
  scripts/validate-pg18.sh --log-dir /tmp/pg18-validation
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --phase)
      if [[ $# -lt 2 || ! "$2" =~ ^(all|sources|full|slim|checks|checks-extensions|checks-pgmq|checks-postgis|checks-packages|checks-legacy-upgrades)$ ]]; then
        echo "Invalid or missing --phase" >&2
        exit 2
      fi
      PHASE="$2"
      shift 2
      ;;
    --log-dir)
      if [[ $# -lt 2 || -z "${2:-}" ]]; then
        echo "Missing value for --log-dir" >&2
        usage >&2
        exit 2
      fi
      LOG_DIR="$2"
      shift 2
      ;;
    --image-tag)
      if [[ $# -lt 2 || -z "${2:-}" ]]; then
        echo "Missing value for --image-tag" >&2
        usage >&2
        exit 2
      fi
      IMAGE_TAG="$2"
      shift 2
      ;;
    --skip-nix-builds)
      RUN_NIX_BUILDS=false
      shift
      ;;
    --skip-docker-build)
      RUN_DOCKER_BUILD=false
      shift
      ;;
    --skip-docker-test)
      RUN_DOCKER_TEST=false
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

mkdir -p "$LOG_DIR"
SUMMARY_FILE="$LOG_DIR/summary.txt"
if [[ "$PHASE" == all || "$PHASE" == sources ]]; then
  : > "$SUMMARY_FILE"
fi

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$SUMMARY_FILE"
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    log "ERROR missing required command: $1"
    exit 1
  fi
}

metrics() {
  {
    printf "[%s] METRICS %s\n" "$(date -u +%FT%TZ)" "$*"
    df -h "$ROOT_DIR" /nix 2>/dev/null || df -h "$ROOT_DIR"
    free -h 2>/dev/null || true
  } | tee -a "$SUMMARY_FILE"
}

nix_failure_diagnostics() {
  local name="$1"
  local diagnostics="$LOG_DIR/${name}-nix-diagnostics.txt"
  # Best effort: journals can be absent or inaccessible on non-systemd hosts.
  {
    echo "Nix daemon journal (last 80 lines; may be unavailable):"
    if command -v journalctl >/dev/null 2>&1; then
      timeout 10 journalctl -b -u nix-daemon.service --no-pager -n 80 2>&1 || true
      echo "Kernel memory/OOM events (last 2000 lines; may be unavailable):"
      timeout 10 journalctl -b -k --no-pager -n 2000 2>&1 | grep -Ei 'out of memory|oom.kill|killed process|memory cgroup' | tail -80 || true
    else
      echo "journalctl unavailable"
    fi
  } > "$diagnostics" 2>&1 || true
  log "Nix failure diagnostics: $diagnostics (best effort)"
}

run_step() {
  local name="$1"
  shift
  local logfile="$LOG_DIR/${name}.log"
  local started=$SECONDS
  log "START $name"
  metrics "$name start"
  (
    sleep_pid=
    trap '[[ -z "$sleep_pid" ]] || kill "$sleep_pid" 2>/dev/null || true; exit 0' TERM INT
    while :; do
      sleep 60 &
      sleep_pid=$!
      wait "$sleep_pid" || exit 0
      sleep_pid=
      metrics "$name heartbeat elapsed_seconds=$((SECONDS - started))"
    done
  ) &
  local heartbeat_pid=$!
  set +e
  (
    cd "$ROOT_DIR"
    "$@"
  ) > >(tee "$logfile") 2>&1
  local status=$?
  kill "$heartbeat_pid" 2>/dev/null || true
  wait "$heartbeat_pid" 2>/dev/null || true
  set -e
  metrics "$name end elapsed_seconds=$((SECONDS - started))"
  if [[ $status -ne 0 ]]; then
    log "FAIL  $name exit_code=$status logfile=$logfile"
    if [[ "$1" == nix ]]; then
      nix_failure_diagnostics "$name"
    fi
    exit "$status"
  fi
  log "DONE  $name"
}

log "ROOT_DIR=$ROOT_DIR"
log "LOG_DIR=$LOG_DIR"
log "IMAGE_TAG=$IMAGE_TAG"
log "RUN_NIX_BUILDS=$RUN_NIX_BUILDS"
log "RUN_DOCKER_BUILD=$RUN_DOCKER_BUILD"
log "RUN_DOCKER_TEST=$RUN_DOCKER_TEST"

if [[ "$PHASE" != all && ( "$RUN_NIX_BUILDS" != true || "$RUN_DOCKER_BUILD" != false || "$RUN_DOCKER_TEST" != false ) ]]; then
  echo "--phase requires --skip-docker-build --skip-docker-test and Nix builds enabled" >&2
  exit 2
fi

if [[ "$RUN_NIX_BUILDS" == true || "$RUN_DOCKER_TEST" == true ]]; then
  require_cmd nix
fi

if [[ "$RUN_DOCKER_BUILD" == true ]]; then
  require_cmd docker
fi

if [[ "$RUN_NIX_BUILDS" == true ]]; then
  require_cmd python3
  if [[ "$PHASE" == all || "$PHASE" == sources ]]; then
    run_step 00-sources python3 scripts/check-pg18-sources.py
  fi
  if [[ "$PHASE" == all || "$PHASE" == full ]]; then
    run_step 01-psql_18_bin nix build .#psql_18/bin -L
  fi
  if [[ "$PHASE" == all || "$PHASE" == slim ]]; then
    run_step 02-psql_18_slim_bin nix build .#psql_18_slim/bin -L
  fi

  if [[ "$PHASE" == all || "$PHASE" == checks || "$PHASE" == checks-extensions ]]; then
    run_step 03-ext-pg_jsonschema nix build .#checks.x86_64-linux.ext-pg_jsonschema -L
    run_step 04-ext-pgaudit nix build .#checks.x86_64-linux.ext-pgaudit -L
  fi
  if [[ "$PHASE" == all || "$PHASE" == checks || "$PHASE" == checks-pgmq ]]; then
    run_step 05-ext-pg18-pgmq nix build .#checks.x86_64-linux.ext-pg18-pgmq -L
  fi
  if [[ "$PHASE" == all || "$PHASE" == checks || "$PHASE" == checks-postgis ]]; then
    run_step 06-ext-pg18-postgis nix build .#checks.x86_64-linux.ext-pg18-postgis -L
  fi
  if [[ "$PHASE" == checks-legacy-upgrades ]]; then
    run_step legacy-ext-pgmq nix build .#checks.x86_64-linux.ext-pgmq -L
    run_step legacy-ext-postgis nix build .#checks.x86_64-linux.ext-postgis -L
  fi
  if [[ "$PHASE" == all || "$PHASE" == checks || "$PHASE" == checks-extensions ]]; then
    run_step 07-ext-vector nix build .#checks.x86_64-linux.ext-vector -L
    run_step 08-ext-pg_cron nix build .#checks.x86_64-linux.ext-pg_cron -L
    run_step 09-ext-pg_net nix build .#checks.x86_64-linux.ext-pg_net -L
  fi
  if [[ "$PHASE" == all || "$PHASE" == checks || "$PHASE" == checks-packages ]]; then
    run_step 10-check-psql_18 nix build .#checks.x86_64-linux.psql_18 -L
    run_step 11-check-psql_18_slim nix build .#checks.x86_64-linux.psql_18_slim -L
    run_step 12-check-postgresql_18_debug nix build .#checks.x86_64-linux.postgresql_18_debug -L
    run_step 13-check-postgresql_18_src nix build .#checks.x86_64-linux.postgresql_18_src -L
  fi
fi

export_seed() {
  local dest="$1" seed_out seed_free_kib status
  local seed_limit_kib=4194304
  local -a seed_paths
  require_cmd nix
  require_cmd nix-store
  require_cmd gzip
  mkdir -p "$dest"
  if [[ -e "$dest/requisites" || -L "$dest/requisites" || -e "$dest/seed.nix.gz" || -L "$dest/seed.nix.gz" ]]; then
    log "ERROR seed export destination already contains requisites or seed.nix.gz: $dest"
    return 1
  fi
  seed_out="$(cd "$ROOT_DIR" && nix eval --raw .#psql_18_slim/bin.outPath)"
  nix-store --check-validity "$seed_out" || { log "ERROR slim output is not valid: $seed_out"; return 1; }
  seed_free_kib="$(df -Pk "$dest" | awk 'NR == 2 {print $4}')"
  if [[ ! "$seed_free_kib" =~ ^[0-9]+$ ]] || (( seed_free_kib < seed_limit_kib )); then
    log "ERROR PG18 Docker seed requires 4 GiB free in $dest"
    return 1
  fi
  nix-store --query --requisites "$seed_out" > "$dest/requisites"
  mapfile -t seed_paths < "$dest/requisites"
  rm -f "$dest/requisites"
  if (( ${#seed_paths[@]} == 0 )); then
    log "ERROR PG18 Docker seed has an empty closure"
    return 1
  fi
  log "Exporting PG18 Docker seed closure (${#seed_paths[@]} paths; maximum 4 GiB compressed)"
  if (ulimit -f "$seed_limit_kib"; nix-store --export "${seed_paths[@]}" | gzip -1 > "$dest/seed.nix.gz"); then
    log "PG18 Docker seed exported: $seed_out ($(wc -c < "$dest/seed.nix.gz") bytes)"
  else
    status=$?
    rm -f "$dest/seed.nix.gz"
    log "ERROR PG18 Docker seed export failed: exit_code=$status"
    return "$status"
  fi
}

if [[ -n "${PG18_DOCKER_SEED_EXPORT_DIR:-}" ]]; then
  if [[ "$PHASE" != slim || "$RUN_NIX_BUILDS" != true ]]; then
    log "ERROR seed export requires the slim build phase"
    exit 2
  fi
  export_seed "$PG18_DOCKER_SEED_EXPORT_DIR"
fi

if [[ "$RUN_DOCKER_BUILD" == true ]]; then
  docker_args=(build -f Dockerfile-18 -t "$IMAGE_TAG")
  if [[ -n "${PG18_DOCKER_SEED_DIR:-}" || -n "${PG18_DOCKER_SEED_SHA256:-}" ]]; then
    if [[ -z "${PG18_DOCKER_SEED_DIR:-}" || ! "${PG18_DOCKER_SEED_SHA256:-}" =~ ^[0-9a-f]{64}$ || ! -s "$PG18_DOCKER_SEED_DIR/seed.nix.gz" ]]; then
      log "ERROR required PG18 Docker seed or SHA256 is missing or invalid"
      exit 1
    fi
    require_cmd sha256sum
    if ! printf '%s  %s\n' "$PG18_DOCKER_SEED_SHA256" "$PG18_DOCKER_SEED_DIR/seed.nix.gz" | sha256sum --check --status; then
      log "ERROR PG18 Docker seed SHA256 mismatch"
      exit 1
    fi
    docker_args+=(--build-context "pg18seed=$PG18_DOCKER_SEED_DIR" --build-arg PG18_REQUIRE_SEED=1)
  elif [[ "${PG18_DOCKER_NIX_SEED:-0}" == 1 ]]; then
    require_cmd nix
    require_cmd nix-store
    seed_out="$(cd "$ROOT_DIR" && nix eval --raw .#psql_18_slim/bin.outPath)"
    seed_free_kib="$(df -Pk /tmp | awk 'NR == 2 {print $4}')"
    if nix-store --check-validity "$seed_out" >/dev/null 2>&1 && [[ "$seed_free_kib" =~ ^[0-9]+$ ]] && (( seed_free_kib >= 4194304 )); then
      SEED_DIR="$(mktemp -d /tmp/pg18-seed.XXXXXXXX)"
      trap '[[ -z "$SEED_DIR" ]] || rm -rf -- "$SEED_DIR"' EXIT
      trap 'exit 130' INT
      trap 'exit 143' TERM
      export_seed "$SEED_DIR"
      docker_args+=(--build-context "pg18seed=$SEED_DIR")
    else
      log "PG18 Docker seed unavailable; using cold build"
    fi
  fi
  run_step 14-docker-build docker "${docker_args[@]}" .
fi

if [[ "$RUN_DOCKER_TEST" == true ]]; then
  run_step 15-docker-image-test nix run .#docker-image-test-pg18 -- --no-build --image-tag "$IMAGE_TAG" Dockerfile-18
fi

log "PG18 validation phase $PHASE finished successfully"
log "Summary file: $SUMMARY_FILE"
