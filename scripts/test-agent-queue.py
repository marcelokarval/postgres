#!/usr/bin/env python3
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("agent_queue", ROOT / "scripts/agent-queue.py")
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)


class QueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Synthetic history only in tests: preserve real graph/fingerprints, emulate accepted records.
        cls.raw = queue.progress.plan(queue.progress.ROOT)
        for task in cls.raw.values():
            task["state"] = "DONE" if task["checked"] else "TODO"
        cls.raw["make-ddl-installs-atomic/1.1"]["state"] = "TODO"
        cls.raw["add-platform-baseline/5.1"]["state"] = "TODO"
        cls.contracts = queue.progress.read(queue.progress.ROOT / "coverage/implementation.json")

    def setUp(self):
        self.tasks = queue.manifest(self.raw, self.contracts)
        self.state = {"version": 1, "reservations": {}}
        self.key = "make-ddl-installs-atomic/1.1"

    def args(self, command, **kw):
        fields = dict(command=command, task=self.key, owner="terra", worktree="worktree-a", path=["database/ddl/new.sql"])
        fields.update(kw)
        return argparse.Namespace(**fields)

    def test_catalog_and_acceptance_preserved(self):
        self.assertEqual(len(self.tasks), 254)
        for key, task in self.tasks.items():
            self.assertEqual(task["acceptance_requires"], self.raw[key]["requires"])
        self.assertTrue(self.tasks[self.key]["eligible"])
        self.assertFalse(self.tasks[self.key]["acceptance_ready"])
        self.assertTrue(self.tasks[self.key]["early_preparation"])
        self.assertEqual(set(queue.FRONTS.values()), {"infra", "ddl", "api", "events-lab"})
        self.assertEqual(self.tasks["add-fastapi-contracts/3.1"]["kind"], "proof")
        self.assertEqual(self.tasks["harden-pg18-distribution/1.2"]["kind"], "proof")

    def test_prerequisite_and_proof_cannot_be_shortcut(self):
        tasks = {k: dict(v) for k, v in self.raw.items()}
        tasks["add-platform-baseline/2.3"]["state"] = "TODO"
        self.assertFalse(queue.manifest(tasks, self.contracts)[self.key]["eligible"])
        tasks = {k: dict(v) for k, v in self.raw.items()}
        tasks["add-platform-baseline/5.1"]["state"] = "DONE"
        tasks["enforce-domain-invariants/2.2"]["state"] = "TODO"
        self.assertFalse(queue.manifest(tasks, self.contracts)["add-fastapi-contracts/2.2"]["eligible"])
        tasks["enforce-domain-invariants/2.2"]["state"] = "DONE"
        self.assertTrue(queue.manifest(tasks, self.contracts)["add-fastapi-contracts/2.2"]["eligible"])
        tasks["add-fastapi-contracts/3.1"]["state"] = "TODO"
        self.assertFalse(queue.manifest(tasks, self.contracts)["deliver-durable-events/1.1"]["eligible"])
        self.assertFalse(queue.manifest(tasks, self.contracts)["verify-platform-readiness/2.1"]["eligible"])
        for key in ("add-fastapi-contracts/3.1", "add-fastapi-contracts/3.2", "deliver-durable-events/6.1"):
            bad = {"version": 1, "contracts": {key: {"contract": "proof", "implementation_requires": ["add-platform-baseline/1.3"]}}}
            with self.subTest(task=key), self.assertRaises(ValueError):
                queue.manifest(self.raw, bad)

    def test_state_transitions_and_review_identity(self):
        queue.mutate(self.state, self.tasks, self.args("reserve"))
        queue.mutate(self.state, self.tasks, self.args("prepare"))
        with self.assertRaises(ValueError):
            queue.mutate(self.state, self.tasks, self.args("review", technical="terra", semantic="sol2"))
        # Mutations must be used with a fresh snapshot after failed validation.
        self.state["reservations"][self.key].update(status="prepared")
        queue.mutate(self.state, self.tasks, self.args("review", technical="sol1", semantic="sol2"))
        queue.mutate(self.state, self.tasks, self.args("wait-runtime", reason="PG18 unavailable"))
        self.assertEqual(self.state["reservations"][self.key]["status"], "awaiting_runtime")
        queue.mutate(self.state, self.tasks, self.args("prepare"))
        queue.mutate(self.state, self.tasks, self.args("release"))
        self.assertFalse(self.state["reservations"])

    def test_conflicts_stale_and_worktree(self):
        queue.mutate(self.state, self.tasks, self.args("reserve", path=["database/ddl"]))
        with self.assertRaises(ValueError):
            queue.mutate(self.state, self.tasks, self.args("prepare", worktree="other"))
        self.state["reservations"][self.key]["fingerprint"] = "stale"
        self.assertEqual(queue.stale_reason(self.key, self.state["reservations"][self.key], self.tasks), "fingerprint changed")
        with self.assertRaisesRegex(ValueError, "stale"):
            queue.mutate(self.state, self.tasks, self.args("prepare"))
        queue.mutate(self.state, self.tasks, self.args("release"))
        queue.mutate(self.state, self.tasks, self.args("reserve"))
        changed = {k: dict(v) for k, v in self.tasks.items()}
        changed[self.key]["eligible"] = False
        changed[self.key]["state"] = "DONE"
        self.assertEqual(queue.stale_reason(self.key, self.state["reservations"][self.key], changed), "task no longer eligible")
        del changed[self.key]
        self.assertEqual(queue.stale_reason(self.key, self.state["reservations"][self.key], changed), "task absent from current plan")
        queue.validate_state(self.state, changed)
        queue.mutate(self.state, changed, self.args("release"))
        self.assertTrue(queue.conflicts("database/ddl", "database/ddl/new.sql"))
        for value in (".", "../outside", "/absolute", "a/../b", "a//b"):
            with self.assertRaises(ValueError):
                queue.path_clean(value)

    def test_progress_keeps_reservation_only_for_same_owner(self):
        queue.mutate(self.state, self.tasks, self.args("reserve"))
        for status in ("IN_PROGRESS", "IMPLEMENTED", "VERIFIED"):
            changed = {k: dict(v) for k, v in self.tasks.items()}
            changed[self.key].update(state=status, eligible=False, progress_owner="terra")
            self.assertIsNone(queue.stale_reason(self.key, self.state["reservations"][self.key], changed))
            with self.assertRaises(ValueError):
                queue.mutate({"version": 1, "reservations": {}}, changed, self.args("reserve"))
            changed[self.key]["progress_owner"] = "other"
            self.assertEqual(queue.stale_reason(self.key, self.state["reservations"][self.key], changed), "progress owner changed")
        for status in ("BLOCKED", "DONE"):
            changed = {k: dict(v) for k, v in self.tasks.items()}
            changed[self.key].update(state=status, eligible=False, progress_owner="terra")
            self.assertEqual(queue.stale_reason(self.key, self.state["reservations"][self.key], changed), "task no longer eligible")

    def test_reservation_conflicts_and_fronts(self):
        queue.mutate(self.state, self.tasks, self.args("reserve", path=["shared"]))
        other = "harden-pg18-distribution/1.1"
        self.tasks[other]["eligible"] = True
        with self.assertRaisesRegex(ValueError, "conflicting"):
            queue.mutate(self.state, self.tasks, self.args("reserve", task=other, path=["shared/file"], owner="other", worktree="b"))
        del self.state["reservations"][other]
        self.tasks[other]["front"] = self.tasks[self.key]["front"]
        with self.assertRaisesRegex(ValueError, "front already"):
            queue.mutate(self.state, self.tasks, self.args("reserve", task=other, path=["separate"], owner="other", worktree="b"))

    def test_review_releases_front_but_keeps_paths(self):
        queue.mutate(self.state, self.tasks, self.args("reserve", path=["shared"]))
        queue.mutate(self.state, self.tasks, self.args("prepare"))
        queue.mutate(self.state, self.tasks, self.args("review", technical="sol1", semantic="sol2"))
        other = "harden-pg18-distribution/1.1"
        self.tasks[other]["eligible"] = True
        self.tasks[other]["front"] = self.tasks[self.key]["front"]
        with self.assertRaisesRegex(ValueError, "conflicting"):
            queue.mutate(self.state, self.tasks, self.args("reserve", task=other, path=["shared/file"], owner="other", worktree="b"))
        del self.state["reservations"][other]
        queue.mutate(self.state, self.tasks, self.args("reserve", task=other, path=["separate"], owner="other", worktree="b"))
        self.assertEqual(len(self.state["reservations"]), 2)
        queue.add_availability(self.tasks, self.state)
        self.assertFalse(self.tasks[self.key]["available"])
        self.assertFalse(self.tasks[other]["available"])
        queue.mutate(self.state, self.tasks, self.args("wait-runtime", reason="missing runtime"))
        with self.assertRaisesRegex(ValueError, "front already"):
            queue.mutate(self.state, self.tasks, self.args("prepare"))

    def test_cli_requires_real_evaluate(self):
        # This test verifies no test-only plan fallback, whatever the checkout history.
        source = (ROOT / "scripts/agent-queue.py").read_text()
        self.assertIn("progress.evaluate(progress.ROOT)", source)
        self.assertNotIn("progress.plan(", source)
        result = subprocess.run([sys.executable, "scripts/agent-queue.py", "--help"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
