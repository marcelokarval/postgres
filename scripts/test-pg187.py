"""Offline checks for the PG18.7 distribution inputs and library map."""
import base64
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_postgres_pin_and_legacy_expectations(self):
        config = (ROOT / "nix/config.nix").read_text()
        self.assertRegex(config, r'"18"\s*=\s*\{\s*version = "18\.7";\s*hash = "sha256-RB365CgMrj4EJeX4dvgFWfsHMcFA8ariKz5aVNBBG/0=";')
        self.assertEqual(base64.b64decode("RB365CgMrj4EJeX4dvgFWfsHMcFA8ariKz5aVNBBG/0=").hex(), "441dfae4280cae3e0425e5f876f80559fb0731c140f1aae22b3e5a54d0411bfd")
        expected = (ROOT / "nix/ext/tests/lib.nix").read_text()
        for pair in ('"15" = "15.14"', '"17" = "17.6"', '"18" = "18.7"'):
            self.assertIn(pair, expected)
        audit = json.loads((ROOT / "nix/ext/versions.json").read_text())["pgaudit"]
        self.assertIn("18", audit["18.0"]["postgresql"])

    def test_libraries_are_selected_from_slim_derivations(self):
        nix = (ROOT / "nix/packages/postgres.nix").read_text()
        docker = (ROOT / "Dockerfile-18").read_text()
        self.assertIn('makeOurPostgresPkgs "18" { latestOnly = true; }', nix)
        self.assertIn('builtins.length matches == 1', nix)
        for name in ("pg_cron", "pg_net", "pgaudit", "vector", "pg_jsonschema", "postgis"):
            self.assertRegex(nix, rf'"{name}(?:-3)?\.so" = "{name}";')
        self.assertNotIn('"pgmq.so"', nix)
        self.assertIn('path:.#pg18-docker-library-map', docker)
        self.assertIn('Missing required library:', docker)
        self.assertNotIn('find /nix/store', docker)
        self.assertIn('cores = 1', docker)


if __name__ == "__main__":
    unittest.main()
