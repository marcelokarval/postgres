#!/usr/bin/env python3
"""ShellCheck the actual full and slim PG18 harnesses without building them."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHECKS = ("psql_18", "psql_18_slim")
HARNESS = re.compile(r"^[a-z0-9]+-postgres-18[^/]*-check-harness\.drv$")


def derivation(target):
    result = subprocess.run(
        ["nix", "derivation", "show", target], check=True, capture_output=True, text=True
    )
    data = json.loads(result.stdout)
    if not isinstance(data, dict) or data.get("version") != 4:
        raise ValueError(f"unsupported derivation schema for {target}")
    data = data.get("derivations")
    if not isinstance(data, dict) or len(data) != 1:
        raise ValueError(f"expected exactly one derivation for {target}")
    path, value = next(iter(data.items()))
    if not isinstance(path, str) or not isinstance(value, dict):
        raise ValueError(f"invalid derivation for {target}")
    return path, value


def harness_text(check, store):
    _, root = derivation(f".#checks.x86_64-linux.{check}")
    inputs_obj = root.get("inputs")
    inputs = inputs_obj.get("drvs") if isinstance(inputs_obj, dict) else None
    if not isinstance(inputs, dict):
        raise ValueError(f"{check}: missing inputs.drvs")
    matches = [path for path in inputs if isinstance(path, str) and HARNESS.fullmatch(path)]
    if len(matches) != 1:
        raise ValueError(f"{check}: expected one immediate PG18 harness, found {len(matches)}")
    if not os.path.isabs(store):
        raise ValueError("NIX_STORE_DIR must be absolute")
    path, harness = derivation(str(Path(store) / matches[0]))
    if path != matches[0]:
        raise ValueError(f"{check}: derivation path mismatch")
    env = harness.get("env")
    text = env.get("text") if isinstance(env, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{check}: missing harness env.text")
    return text


def main():
    with tempfile.TemporaryDirectory(prefix="pg18-harness-") as temp:
        store = subprocess.run(
            ["nix", "eval", "--raw", "--expr", "builtins.storeDir"],
            check=True, capture_output=True, text=True,
        ).stdout
        if not os.path.isabs(store) or "\n" in store:
            raise ValueError("invalid Nix store directory")
        for check in CHECKS:
            text = harness_text(check, store)
            path = Path(temp) / f"{check}.sh"
            path.write_text(text, encoding="utf-8")
            print(f"ShellCheck: {check}", flush=True)
            subprocess.run(["shellcheck", "--norc", "--shell=bash", str(path)], check=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"PG18 harness preflight failed: {exc}", file=sys.stderr)
        if isinstance(exc, subprocess.CalledProcessError) and exc.stderr:
            print(exc.stderr, file=sys.stderr)
        sys.exit(1)
