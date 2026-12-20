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
            self.add(name, prefix + "fixture")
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

    def test_requires_supporting_sources(self):
        del self.graph["pgtap-patch.drv"]
        with self.assertRaisesRegex(ValueError, "pgtap-patch"):
            self.select()


if __name__ == "__main__":
    unittest.main()
