#!/usr/bin/env python3
import importlib.util
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("harness", Path(__file__).with_name("check-pg18-harness.py"))
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

NAME = "123abc-postgres-18.7-check-harness.drv"


def response(name, value):
    return subprocess.CompletedProcess([], 0, json.dumps({"version": 4, "derivations": {name: value}}), "")


def replies(text):
    return [response("root.drv", {"inputs": {"drvs": {NAME: {"outputs": ["out"]}}}}),
            response(NAME, {"env": {"text": text}})]


class HarnessTests(unittest.TestCase):
    def test_full_and_slim_are_checked(self):
        with patch.object(harness.subprocess, "run", side_effect=replies("echo ok\n") * 2) as run:
            self.assertEqual(harness.harness_text("psql_18", "/nix/store"), "echo ok\n")
            self.assertEqual(harness.harness_text("psql_18_slim", "/nix/store"), "echo ok\n")
        self.assertIn("psql_18_slim", run.call_args_list[2].args[0][-1])

    def test_missing_or_ambiguous_harness_fails(self):
        for drvs in ({}, {NAME: {}, "abc-postgres-18.8-check-harness.drv": {}}):
            with self.subTest(drvs=drvs), patch.object(harness.subprocess, "run", return_value=response("root.drv", {"inputs": {"drvs": drvs}})):
                with self.assertRaises(ValueError):
                    harness.harness_text("psql_18", "/nix/store")

    def test_bad_schema_and_missing_text_fail(self):
        bad = subprocess.CompletedProcess([], 0, '{"version": 3}', '')
        with patch.object(harness.subprocess, "run", return_value=bad), self.assertRaises(ValueError):
            harness.harness_text("psql_18", "/nix/store")
        with patch.object(harness.subprocess, "run", side_effect=replies("")), self.assertRaises(ValueError):
            harness.harness_text("psql_18", "/nix/store")

    def test_shellcheck_rejects_generated_warning(self):
        if not shutil.which("shellcheck"):
            self.fail("shellcheck is required")
        real_run = subprocess.run
        with patch.object(harness, "harness_text", side_effect=["echo ok\n", "echo $unquoted\n"]), patch.object(harness.subprocess, "run", wraps=subprocess.run) as run:
            run.side_effect = lambda cmd, **kwargs: subprocess.CompletedProcess(cmd, 0, "/nix/store", "") if cmd[0] == "nix" else real_run(cmd, **kwargs)
            with self.assertRaises(subprocess.CalledProcessError):
                harness.main()

    def test_nix_failure_is_not_ignored(self):
        with patch.object(harness.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "nix")), self.assertRaises(subprocess.CalledProcessError):
            harness.harness_text("psql_18", "/nix/store")


if __name__ == "__main__":
    unittest.main()
