"""Build and check the five PG18 entry points from the authority catalog."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ("README.md", "AGENTS.md", "llms.txt", "llms-full.txt", "docs/canonical-docs-index.md")
CATALOG = "docs/governance/authority.json"
START = "<!-- pg18:authority -->"
END = "<!-- /pg18:authority -->"
PLAN = "openspec/README.md"
GUIDES = ("docs/governance/index.md", "docs/wave-0-3.md",
          "docs/contracts/mock-existence.md", "docs/testing/capability-matrix.md")


def target(root, value, field):
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
        raise ValueError(f"{field}: invalid path {value}")
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"{field}: missing or invalid file {value}")
    return path


def catalog(root):
    rows = json.loads((root / CATALOG).read_text())
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{CATALOG}: empty catalog")
    seen = set()
    for row in rows:
        key = row.get("id")
        for field in ("id", "title", "owner", "status"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{CATALOG}: {key} missing {field}")
        if key in seen or row["status"] not in {"accepted", "proposed", "experimental", "local-rc"}:
            raise ValueError(f"{CATALOG}: {key} duplicate id or invalid status")
        seen.add(key)
        for field in ("source", "evidence"):
            if field == "evidence" and row.get(field) is None and row["status"] in {"proposed", "experimental"}:
                continue
            path = target(root, row.get(field), f"{CATALOG} {key} {field}")
            if path.relative_to(root).as_posix() in ENTRIES:
                raise ValueError(f"{key} {field}: circular entry point")
    return rows


def summary(root, entry, rows):
    def link(label, value):
        path = os.path.relpath(root / value, (root / entry).parent)
        return f"[{label}]({path})"

    links = " · ".join(link(label, path) for label, path in zip(
        ("OpenSpec", "ADRs", "Wave 0.3", "Mocks", "PGlite Karval"), (PLAN, *GUIDES)))
    lines = [START, links, "", "RC1 local, base DDL e experimentos Prop4You têm aceites separados.",
             "Consulte `python3 scripts/check-progress.py` antes de iniciar uma tarefa.", "",
             "| Capacidade | Responsável | Estado | Evidência | SHA-256 da fonte (12) |",
             "|---|---|---|---|---|"]
    for row in rows:
        source = row["source"]
        digest = hashlib.sha256((root / source).read_bytes()).hexdigest()[:12]
        proof = link("Ver", row["evidence"]) if row.get("evidence") else "Pendente"
        lines.append(f"| {link(row['title'], source)} | {row['owner']} | {row['status']} | {proof} | `{digest}` |")
    return "\n".join(lines + [END])


def check(root, write=False):
    rows = catalog(root)
    for name in ENTRIES:
        file = root / name
        text = file.read_text()
        if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
            raise ValueError(f"{name}: authority markers")
        updated = text.split(START)[0] + summary(root, name, rows) + text.split(END)[1]
        if write:
            file.write_text(updated)
        elif text != updated:
            raise ValueError(f"{name}: stale summary, run scripts/check-platform-docs.py --write")
    pages = set(ENTRIES + GUIDES + (PLAN,))
    pages.update(str(p.relative_to(root)) for p in (root / "docs/governance").rglob("*.md"))
    for name in sorted(pages):
        page = target(root, name, "page")
        text = page.read_text()
        for url in re.findall(r"\]\(([^)]+)\)", text):
            path = url.split("#")[0]
            if path and not path.startswith(("https://", "http://", "mailto:")):
                target(root, str(Path(name).parent / path), f"{name} link")
        if name in (GUIDES[0], GUIDES[1]) and "```mermaid\n" not in text:
            raise ValueError(f"{name}: missing Mermaid")
    print(f"GOV-01: {len(rows)} capabilities, {len(ENTRIES)} entry points, {len(pages)} pages")


def impact(paths):
    sensitive = ("database/ddl/", "examples/fastapi/", "examples/pglite/", "packages/karval-pglite/",
                 "nix/ext/", "nix/packages/", "openspec/changes/", ".github/workflows/",
                 "scripts/validate-pg18", "scripts/check-pg18", "Dockerfile-18")
    if any(p.startswith(sensitive) for p in paths) and not any(
        p.startswith("docs/") and p.endswith(".md") and (ROOT / p).is_file() for p in paths
    ):
        raise ValueError("Document the change or its lack of user impact in docs/ in this PR")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--base")
    args = parser.parse_args()
    check(ROOT, args.write)
    if args.base:
        paths = subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "--diff-filter=ACMRTD",
             f"{args.base}...HEAD"], cwd=ROOT, text=True).splitlines()
        impact(paths)
