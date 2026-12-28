#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
root="$PWD"
tmp="$(mktemp -d)"
p1='' p2=''
cleanup() { [ -z "$p1" ] || kill "$p1" 2>/dev/null || true; [ -z "$p2" ] || kill "$p2" 2>/dev/null || true; rm -rf "$tmp"; }
trap cleanup EXIT
python3 examples/fastapi/sdk/generate.py
export PYTHONPYCACHEPREFIX="$tmp/pycache"
python3 -m venv "$tmp/venv"
"$tmp/venv/bin/pip" install -q -r examples/fastapi/requirements.txt -r examples/fastapi/sdk/requirements.txt
"$tmp/venv/bin/python" -m compileall -q examples/fastapi/sdk/generated/python
# Build outside the generated source tree; strict is deliberate.
npx --yes --package typescript@5.8.3 tsc --strict --target es2020 --module commonjs --moduleResolution node --lib es2020,dom --rootDir examples/fastapi/sdk --outDir "$tmp/ts" examples/fastapi/sdk/smoke/typescript_smoke.ts
cp -R examples/fastapi/sdk/generated/dart "$tmp/dart"
cp examples/fastapi/sdk/pubspec.lock "$tmp/dart/pubspec.lock"
mkdir "$tmp/dart/bin"
cp examples/fastapi/sdk/smoke/dart_smoke.dart "$tmp/dart/bin/smoke.dart"
if [ "${SDK_DART_PUB_OFFLINE:-0}" = 1 ]; then
  dart pub get --offline --enforce-lockfile --directory "$tmp/dart"
else
  dart pub get --enforce-lockfile --directory "$tmp/dart"
fi
dart analyze --no-fatal-warnings "$tmp/dart/lib" "$tmp/dart/bin/smoke.dart"
start_mock() {
  PYTHONPATH="$root/examples/fastapi:$root/examples/fastapi/sdk/smoke" "$tmp/venv/bin/python" -m uvicorn app:app --host 127.0.0.1 --port 18761 >"$tmp/mock.log" 2>&1 & p1=$!
  PYTHONPATH="$root/examples/fastapi:$root/examples/fastapi/sdk/smoke" "$tmp/venv/bin/python" -m uvicorn unavailable:app --host 127.0.0.1 --port 18762 >"$tmp/unavailable.log" 2>&1 & p2=$!
  for _ in $(seq 1 100); do
    if ! kill -0 "$p1" 2>/dev/null || ! kill -0 "$p2" 2>/dev/null; then cat "$tmp/mock.log" "$tmp/unavailable.log"; return 1; fi
    if curl -fs -o /dev/null http://127.0.0.1:18761/openapi.json && curl -fs -o /dev/null http://127.0.0.1:18762/openapi.json; then return; fi
    sleep 0.1
  done
  cat "$tmp/mock.log" "$tmp/unavailable.log"; return 1
}
stop_mock() { kill "$p1" "$p2"; wait "$p1" "$p2" 2>/dev/null || true; p1=''; p2=''; }
start_mock
PYTHONPATH="$root/examples/fastapi/sdk/generated/python" MOCK_URL=http://127.0.0.1:18761 UNAVAILABLE_URL=http://127.0.0.1:18762 "$tmp/venv/bin/python" examples/fastapi/sdk/smoke/python_smoke.py
stop_mock
start_mock
node "$tmp/ts/smoke/typescript_smoke.js"
stop_mock
start_mock
(cd "$tmp/dart" && dart --enable-asserts run bin/smoke.dart)
