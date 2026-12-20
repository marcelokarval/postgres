"""Exercise GOV-01 against temporary documentation fixtures."""
import json
import re
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

gate = runpy.run_path(str(Path(__file__).with_name("check-platform-docs.py")))


class DocumentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.catalog = self.root / gate["CATALOG"]
        self.rows = gate["catalog"](gate["ROOT"])
        pages = set(gate["ENTRIES"] + gate["GUIDES"] + gate["PLATFORM_GUIDES"] + (gate["PLAN"],))
        pages.update(str(p.relative_to(gate["ROOT"])) for p in
                     (gate["ROOT"] / "docs/governance").rglob("*.md"))
        files = {row[field] for row in self.rows for field in ("source", "evidence") if row.get(field)}
        for page in pages:
            for url in re.findall(r"\]\(([^)]+)\)", (gate["ROOT"] / page).read_text()):
                link = url.split("#")[0]
                if link and "://" not in link:
                    files.add(str((Path(page).parent / link)))
        for entry in files | pages:
            dest = self.root / entry
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(gate["ROOT"] / entry, dest)
        self.catalog.parent.mkdir(exist_ok=True, parents=True)
        self.catalog.write_text(json.dumps(self.rows))

    def test_all_entries_and_links(self):
        gate["check"](gate["ROOT"])

    def test_stale_entry(self):
        for entry in gate["ENTRIES"]:
            with self.subTest(entry=entry):
                path = self.root / entry
                old = path.read_text()
                path.write_text(old.replace(gate["START"], gate["START"] + " drift"))
                with self.assertRaisesRegex(ValueError, entry):
                    gate["check"](self.root)
                path.write_text(old)

    def test_missing_evidence(self):
        accepted = next(row for row in self.rows if row["status"] == "accepted")
        accepted["evidence"] = None
        self.catalog.write_text(json.dumps(self.rows))
        with self.assertRaisesRegex(ValueError, "evidence"):
            gate["check"](self.root)

    def test_missing_source(self):
        self.rows[0]["source"] = "docs/missing.md"
        self.catalog.write_text(json.dumps(self.rows))
        with self.assertRaisesRegex(ValueError, "source.*missing.md"):
            gate["check"](self.root)

    def test_break_link(self):
        with (self.root / "README.md").open("a") as file:
            file.write("\n[missing](missing.md)\n")
        with self.assertRaisesRegex(ValueError, "README.md link.*missing.md"):
            gate["check"](self.root)

    def test_reference_and_anchor(self):
        page = self.root / "README.md"
        original = page.read_text()
        for broken in ("[a][missing]", "[a]: missing.md", "[a](#missing-anchor)"):
            with self.subTest(broken=broken):
                page.write_text(original + "\n" + broken + "\n")
                with self.assertRaisesRegex(ValueError, "README.md"):
                    gate["check"](self.root)

    def test_removed_capability(self):
        self.rows = [r for r in self.rows if r["id"] != "ddl-base"]
        self.catalog.write_text(json.dumps(self.rows))
        with self.assertRaisesRegex(ValueError, "ddl-base"):
            gate["catalog"](self.root)

    def test_documentation_impact(self):
        gate["impact"](["openspec/changes/add-fastapi-contracts/tasks.md", "docs/wave-0-3.md"])
        with self.assertRaisesRegex(ValueError, "docs/"):
            gate["impact"](["database/ddl/base/0002_extensions.sql"])
        for path in ("flake.nix", "docker/postgres18.portainer.stack.yml"):
            with self.assertRaisesRegex(ValueError, "infra"):
                gate["impact"]([path, "docs/canonical-docs-index.md"])


if __name__ == "__main__":
    unittest.main()
