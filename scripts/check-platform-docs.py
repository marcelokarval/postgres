"""Build and check the five PG18 entry points from the authority catalog."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ("README.md", "AGENTS.md", "llms.txt", "llms-full.txt", "docs/canonical-docs-index.md")
CATALOG = "docs/governance/authority.json"
START = "<!-- pg18:authority -->"
END = "<!-- /pg18:authority -->"
PLAN = "openspec/README.md"
GUIDES = ("docs/governance/index.md", "docs/wave-0-3.md",
          "docs/contracts/mock-existence.md", "docs/testing/capability-matrix.md")
PLATFORM_GUIDES = ("docs/platform/agents/README.md", "docs/platform/inventory/README.md",
                   "docs/testing/karval-pglite.md", "docs/contracts/fastapi-mock.md",
                   "docs/contracts/sdk-2a.md")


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
    required = {"plan-openspec", "pg18-pure-rc1", "ddl-base", "prop4you-ddl",
                "architecture-single-instance", "architecture-sql-http", "architecture-extensions",
                "karval-pglite", "mock-existence", "postgrest-proof"}
    if not required <= seen:
        raise ValueError(f"{CATALOG}: missing capabilities {required - seen}")
    changes = {str(f.relative_to(root)) for f in (root / "openspec/changes").glob("*/proposal.md")}
    missing = changes - {row["source"] for row in rows}
    if missing:
        raise ValueError(f"{CATALOG}: unclassified proposals {missing}")
    states = {r["id"]: r["status"] for r in rows}
    if states["pg18-pure-rc1"] != "local-rc" or states["prop4you-ddl"] != "experimental":
        raise ValueError(f"{CATALOG}: RC1 and Prop4You scope drift")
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
    pages = set(ENTRIES + GUIDES + PLATFORM_GUIDES + (PLAN,))
    pages.update(str(p.relative_to(root)) for p in (root / "docs/governance").rglob("*.md"))
    for name in sorted(pages):
        page = target(root, name, "page")
        text = page.read_text()
        refs = dict(re.findall(r"^\[([^\]]+)\]:\s*(\S+)", text, re.M))
        for label, ref in re.findall(r"\[([^\]]+)\]\[([^\]]*)\]", text):
            if (ref or label) not in refs:
                raise ValueError(f"{name} missing link definition {ref or label}")
        for url in [*refs.values(), *re.findall(r"\]\(([^)]+)\)", text)]:
            if url.startswith(("https://", "http://", "mailto:")):
                continue
            path, _, fragment = unquote(url).partition("#")
            linked = target(root, str(Path(name).parent / path), f"{name} link") if path else page
            if fragment:
                titles = re.findall(r"^#{1,6}\s+(.+)$", linked.read_text(), re.M)
                anchors = {re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles}
                if fragment not in anchors:
                    raise ValueError(f"{name} missing anchor {url}")
        if name in (GUIDES[0], GUIDES[1]) and "```mermaid\n" not in text:
            raise ValueError(f"{name}: missing Mermaid")
    print(f"GOV-01: {len(rows)} capabilities, {len(ENTRIES)} entry points, {len(pages)} pages")


def impact(paths):
    areas = {
        "contracts": ("examples/fastapi/", "packages/sdk", "openspec/changes/add-fastapi-contracts/"),
        "lab": ("examples/pglite/", "packages/karval-pglite/", "openspec/changes/add-pglite-agent-labs/"),
        "ddl": ("database/ddl/", "openspec/changes/make-ddl-", "openspec/changes/enforce-domain-"),
        "infra": ("nix/", "flake.", "docker/", "Dockerfile", ".github/workflows/",
                  ".github/actions/", "scripts/validate-pg18", "scripts/check-pg18", "scripts/promote-pg18",
                  "scripts/bootstrap-pg18", "scripts/triage-pg18", "scripts/smoke-pg18",
                  "openspec/changes/harden-pg18-distribution/"),
        "events": ("openspec/changes/deliver-durable-events/", "workers/"),
        "governance": ("openspec/changes/add-platform-baseline/", "openspec/changes/verify-platform-",
                       "scripts/check-platform-docs", "scripts/governance-docs", "scripts/test-governance-",
                       "scripts/check-progress", "scripts/check-spec-coverage"),
    }
    required = {key for key, prefixes in areas.items() if any(p.startswith(prefixes) for p in paths)}
    covered = set()
    for name in paths:
        if name.startswith("docs/") and name.endswith(".md") and (ROOT / name).is_file():
            for tags in re.findall(r"^<!-- impact: ([a-z ]+) -->$", (ROOT / name).read_text(), re.M):
                covered.update(tags.split())
    if required - covered:
        raise ValueError(f"Document impact in docs/ for {sorted(required - covered)}")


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
