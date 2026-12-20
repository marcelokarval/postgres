"""Exercise workflow policy against disposable copies of the fork CI."""
import json
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
policy = runpy.run_path(str(ROOT / "scripts/check-workflows.py"))
check = policy["check"]
check_steps = policy["check_steps"]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / ".github", self.root / ".github")
        self.inventory = self.root / "openspec/coverage/workflows.json"
        self.inventory.parent.mkdir(parents=True)
        shutil.copy(ROOT / "openspec/coverage/workflows.json", self.inventory)
        self.workflows = self.root / ".github/workflows"

    def test_regressions(self):
        path = self.workflows / "ci.yml"
        original = path.read_text()
        for old, new, error in [
            ("contents: read", "contents: write", "read-only"),
            ("actions/checkout@", "supabase/postgres/.github/actions/shared-checkout@HEAD #", "unpinned"),
            ("actions/checkout@", "./.github/actions/missing #", "missing action"),
            ("ubuntu-24.04", "ubuntu-latest", "drift"),
            ("    steps:", "    needs: absent\n    steps:", "dependency"),
        ]:
            with self.subTest(error=error):
                path.write_text(original.replace(old, new))
                with self.assertRaisesRegex(ValueError, error):
                    check(self.root)

    def test_nix_cache_subpaths_require_pinned_exact_actions(self):
        sha = "a" * 40
        for action in ("restore", "save"):
            check_steps(self.root, [{"uses": f"nix-community/cache-nix-action/{action}@{sha}"}], "test")
        for ref in (
            "nix-community/cache-nix-action/restore@v6",
            "nix-community/cache-nix-action/save@HEAD",
            f"nix-community/cache-nix-action/delete@{sha}",
            f"nix-community/cache-nix-action/restore/extra@{sha}",
            f"other/cache-nix-action/restore@{sha}",
            f"nix-community/other/restore@{sha}",
            "nix-community/cache-nix-action/save@" + "A" * 40,
        ):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "unpinned or unsupported"):
                check_steps(self.root, [{"uses": ref}], "test")

    def test_manual_even_if_inventory_changes(self):
        for name in ["pg18-validation-self-hosted.yml", "update-flake-lock.yml"]:
            path = self.workflows / name
            data = json.loads(self.inventory.read_text())
            data[name]["events"].insert(0, "push")
            self.inventory.write_text(json.dumps(data))
            path.write_text(path.read_text().replace("on:\n", "on:\n  push:\n", 1))
            with self.assertRaisesRegex(ValueError, name + " requires manual"):
                check(self.root)
            shutil.copy(ROOT / ".github/workflows" / name, path)
            shutil.copy(ROOT / "openspec/coverage/workflows.json", self.inventory)

    def test_unclassified(self):
        (self.workflows / "extra.yaml").touch()
        with self.assertRaisesRegex(ValueError, "Unclassified"):
            check(self.root)


if __name__ == "__main__":
    unittest.main()
