#!/usr/bin/env python3
"""Offline structural comparison of two captured smoke runs; never runs Docker."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
RELEASE = ROOT / 'docs/releases/18.0.0.001-karval-pure-rc1.md'
PIN = ROOT / 'nix/config.nix'
DIGEST_REF = 'registry.arthuragrelli.com/supabase-postgres@sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f'
ID = re.compile(r'sha256:[0-9a-f]{64}\Z')
SHA = re.compile(r'[0-9a-f]{40}\Z')
EXTENSIONS = 'pg_cron pg_net pgaudit pgmq postgis pg_jsonschema vector rum pgroonga pgroonga_database index_advisor wal2json pg_repack plpgsql_check pgjwt pgrouting pgtap http pg_hashids pgsodium pg_graphql pg_stat_monitor pg_partman supabase_vault hypopg pg_tle wrappers'.split()
MARKERS = ['== starting disposable PG18 smoke ==', '-- version/preload --', '-- logical decoding with wal2json --', '-- create extension smoke --'] + ['OK:' + x for x in EXTENSIONS] + ['-- functional probes --', '-- library-only surfaces --', 'PG18_FULL_PARITY_SMOKE_OK']
SMOKE = ROOT / 'scripts/smoke-pg18-full-parity.sh'
WAL_MARKER = '-- logical decoding with wal2json --'
BLOCK_START = b'echo "-- logical decoding with wal2json --"\n'
BLOCK_END = b'echo "-- create extension smoke --"\n'
BLOCK_SHA256 = '31ca4e3b6e6e00fe72bab0f7802dc8d4551796bec195f613103267ee5944c3f1'
PRELOAD = 'pg_stat_statements, pgaudit, pg_cron, pg_net, pg_tle, safeupdate'

class Invalid(Exception):
    pass

def require(condition, message):
    if not condition:
        raise Invalid(message)

def read(path):
    try:
        raw = Path(path).read_bytes()
        return raw, raw.decode('utf-8')
    except (OSError, UnicodeError):
        raise Invalid('arquivo ausente ou não UTF-8') from None

def unique_line(lines, prefix):
    values = [line[len(prefix):] for line in lines if line.startswith(prefix)]
    require(len(values) == 1 and values[0] != '', 'campo ausente ou ambíguo: ' + prefix)
    return values[0]

def prepare_rc1(source, destination):
    raw, _ = read(source)
    require(raw.count(BLOCK_START) == 1 and raw.count(BLOCK_END) == 1, 'âncoras do smoke ausentes ou ambíguas')
    start, end = raw.index(BLOCK_START), raw.index(BLOCK_END)
    require(start < end and hashlib.sha256(raw[start:end]).hexdigest() == BLOCK_SHA256, 'bloco wal2json alterado')
    require(raw.count(b'echo "-- version/preload --"\n') == 1 and raw.index(b'echo "-- version/preload --"\n') < start, 'estrutura do smoke alterada')
    output = raw[:start] + raw[end:]
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(output)
    except OSError:
        raise Invalid('não foi possível criar script novo') from None
    return {'source_sha256': hashlib.sha256(raw).hexdigest(), 'prepared_sha256': hashlib.sha256(output).hexdigest(), 'removed_block_sha256': BLOCK_SHA256}

def check(log, status, inspect, expected_id, image, version, label, rc_profile=False):
    raw, content = read(log)
    status_raw, status_text = read(status)
    inspect_raw, inspect_text = read(inspect)
    require(inspect_text in (expected_id, expected_id + '\n'), label + ': inspect divergente ou ambíguo')
    require(status_text in ('0', '0\n'), label + ': status não é zero inequívoco')
    lines = content.splitlines()
    require(len(lines) >= 3 and lines[0] == MARKERS[0] and lines[1] == 'image=' + image and lines[2] == 'expected_image_id=' + expected_id, label + ': cabeçalho fora de ordem')
    require(unique_line(lines, 'image=') == image, label + ': referência de imagem divergente')
    require(unique_line(lines, 'expected_image_id=') == expected_id, label + ': ID esperado divergente')
    errors = [line for line in lines if re.search(r'\bERROR(?:\b|:)', line, re.IGNORECASE)]
    require(len(errors) == 1 and re.fullmatch(r'ERROR:\s+UPDATE requires a WHERE clause', errors[0]) is not None, label + ': erro esperado ausente ou erro inesperado')
    indices = []
    markers = [marker for marker in MARKERS if not (rc_profile and marker == WAL_MARKER)]
    require(not rc_profile or WAL_MARKER not in lines, label + ': marco wal2json inesperado')
    for marker in markers:
        found = [i for i, line in enumerate(lines) if line == marker]
        require(len(found) == 1, label + ': marco ausente ou duplicado')
        indices.append(found[0])
    require(indices == sorted(indices), label + ': marcos fora de ordem')
    require(lines.index('-- functional probes --') < lines.index(errors[0]) < lines.index('-- library-only surfaces --'), label + ': erro esperado fora da seção')
    versions = [line for line in lines if re.match(r'^PostgreSQL\s', line)]
    require(len(versions) == 1 and re.match(r'^PostgreSQL ' + re.escape(version) + r'(?:\s|$)', versions[0]) is not None, label + ': versão divergente ou ambígua')
    require(indices[1] < lines.index(versions[0]) < indices[2], label + ': versão fora da seção')
    require(lines.count(PRELOAD) == 1 and indices[1] < lines.index(PRELOAD) < indices[2], label + ': preload ausente ou ambíguo')
    require(indices[-1] == len(lines) - 1, label + ': conteúdo após sucesso')
    return {'log_sha256': hashlib.sha256(raw).hexdigest(), 'status_sha256': hashlib.sha256(status_raw).hexdigest(), 'inspect_sha256': hashlib.sha256(inspect_raw).hexdigest(), 'image_id': expected_id, 'version': version}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-rc1', metavar='NEW_SCRIPT')
    for name in ('rc-log', 'rc-status', 'rc-inspect', 'rc-id', 'candidate-log', 'candidate-status', 'candidate-inspect', 'candidate-id', 'candidate-sha'):
        p.add_argument('--' + name)
    a = p.parse_args()
    try:
        fields = ('rc_log', 'rc_status', 'rc_inspect', 'rc_id', 'candidate_log', 'candidate_status', 'candidate_inspect', 'candidate_id', 'candidate_sha')
        if a.prepare_rc1:
            require(not any(getattr(a, field) is not None for field in fields), 'preparação não aceita argumentos de comparação')
            print(json.dumps(prepare_rc1(SMOKE, a.prepare_rc1), indent=2))
            return 0
        require(all(getattr(a, field) is not None for field in fields), 'faltam argumentos de comparação')
        registry_id = DIGEST_REF.rsplit('@', 1)[1]
        require(all(ID.fullmatch(value) and value != 'sha256:' + '0' * 64 and value != registry_id for value in (a.rc_id, a.candidate_id)) and a.rc_id != a.candidate_id, 'IDs locais inválidos ou iguais')
        require(SHA.fullmatch(a.candidate_sha), 'SHA do candidato deve ter 40 hexadecimais')
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
        require(head == a.candidate_sha, 'SHA do candidato difere do HEAD')
        _, release = read(RELEASE)
        references = re.findall(r'^digest-pinned reference: (.+)$', release, re.MULTILINE)
        digests = re.findall(r'^registry digest: (.+)$', release, re.MULTILINE)
        require(references == [DIGEST_REF] and digests == [registry_id], 'referência RC1 da release divergente ou ambígua')
        pin_raw, pin = read(PIN)
        matches = re.findall(r'"18"\s*=\s*\{\s*version\s*=\s*"(18\.\d+)";\s*hash\s*=\s*"([^"]+)";', pin)
        require(len(matches) == 1, 'pin PG18 ausente ou ambíguo')
        rc = check(a.rc_log, a.rc_status, a.rc_inspect, a.rc_id, DIGEST_REF, '18.0', 'RC1', rc_profile=True)
        candidate = check(a.candidate_log, a.candidate_status, a.candidate_inspect, a.candidate_id, a.candidate_id, matches[0][0], 'candidato')
        print(json.dumps({'result': 'structural_match', 'candidate_sha': a.candidate_sha, 'nix_pin_version': matches[0][0], 'nix_source_hash': matches[0][1], 'nix_config_sha256': hashlib.sha256(pin_raw).hexdigest(), 'rc1_registry_reference': DIGEST_REF, 'wal2json_comparison': 'not compared on RC1; candidate smoke includes it', 'rc1': rc, 'candidate': candidate}, indent=2))
        return 0
    except (Invalid, OSError, subprocess.CalledProcessError) as exc:
        print('Comparação recusada: ' + (str(exc) if isinstance(exc, Invalid) else 'falha ao verificar repositório'), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
