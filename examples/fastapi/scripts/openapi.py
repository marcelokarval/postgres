"""Regenerate or compare the pinned, sorted OpenAPI contract."""
import difflib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from app import create_app  # noqa: E402

snapshot = root / "openapi.json"
actual = json.dumps(create_app(environment="development").openapi(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
if sys.argv[1:] == ["--write"]:
    snapshot.write_text(actual, encoding="utf-8")
elif not sys.argv[1:]:
    expected = snapshot.read_text(encoding="utf-8")
    if expected != actual:
        sys.stderr.writelines(difflib.unified_diff(expected.splitlines(True), actual.splitlines(True), fromfile="approved/openapi.json", tofile="generated/openapi.json"))
        raise SystemExit(1)
else:
    raise SystemExit("usage: python scripts/openapi.py [--write]")
