"""Offline regression tests for the Nix source selection."""
import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path

audit = runpy.run_path(str(Path(__file__).with_name("check-pg18-sources.py")))


class SourceTests(unittest.TestCase):
    def setUp(self):
        rev = "a" * 40
        self.catalog = {}
        self.graph = {}
        for name, repo in audit["ORIGINS"].items():
            self.catalog[name] = {
                "1": {"hash": name, "rev": rev, "postgresql": ["18"]},
                "2": {"hash": "other", "postgresql": ["17"]},
            }
            self.add(name, f"https://github.com/{repo}/archive/{rev}.tar.gz")
        for name, prefix in audit["EXTRA"].items():
            self.add(name, prefix if name == "postgresql" else prefix + "fixture")
        self.graph["postgresql.drv"]["outputs"]["out"]["hash"] = "sha256-RB365CgMrj4EJeX4dvgFWfsHMcFA8ariKz5aVNBBG/0="
        self.add("other", "https://example.org/legacy")

    def add(self, name, url):
        self.graph[name + ".drv"] = {
            "env": {},
            "structuredAttrs": {"urls": [url]},
            "outputs": {"out": {"hash": name}},
        }

    def select(self):
        with redirect_stdout(io.StringIO()):
            return audit["select_sources"](self.graph, self.catalog)

    def test_selects_only_pg18_and_auxiliary_fetchers(self):
        expected = set(self.graph) - {"other.drv"}
        self.assertEqual(self.select(), sorted(f"/nix/store/{k}^out" for k in expected))

    def test_rejects_legacy_library_name_even_with_matching_hash(self):
        self.add("pg_plan_filter", "https://github.com/pgexperts/plan_filter/archive/old")
        with self.assertRaisesRegex(ValueError, "pg_plan_filter"):
            self.select()

    def test_requires_matching_catalog_hash(self):
        self.catalog["pgmq"]["1"]["hash"] = "wrong"
        with self.assertRaisesRegex(ValueError, "pgmq"):
            self.select()

    def test_rejects_wrong_postgresql_hash(self):
        self.graph["postgresql.drv"]["outputs"]["out"]["hash"] = "wrong"
        with self.assertRaisesRegex(ValueError, "PostgreSQL 18.7"):
            self.select()

    def test_rejects_other_postgresql_source(self):
        self.graph["postgresql.drv"]["structuredAttrs"]["urls"] = [audit["EXTRA"]["postgresql"] + ".other"]
        with self.assertRaisesRegex(ValueError, "postgresql"):
            self.select()

    def test_library_map_rejects_missing_duplicate_and_wrong_path(self):
        validate = audit["validate_library_map"]
        names = sorted(audit["LIBRARIES"])
        lines = [f"{name} /nix/store/{'a' * 32}-extension/lib/{name}" for name in names]
        validate("\n".join(lines))
        for invalid in ("", "\n".join(lines[:-1]), "\n".join(lines + [lines[0]]),
                        "\n".join([lines[0].replace("/lib/", "/other/")] + lines[1:])):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                validate(invalid)

    def test_library_map_requires_wal2json(self):
        self.assertIn("wal2json.so", audit["LIBRARIES"])
        lines = [f"{name} /nix/store/{'a' * 32}-extension/lib/{name}"
                 for name in sorted(audit["LIBRARIES"]) if name != "wal2json.so"]
        with self.assertRaisesRegex(ValueError, "wal2json.so"):
            audit["validate_library_map"]("\n".join(lines))

    def test_requires_supporting_sources(self):
        del self.graph["pgtap-patch.drv"]
        with self.assertRaisesRegex(ValueError, "pgtap-patch"):
            self.select()


if __name__ == "__main__":
    unittest.main()
