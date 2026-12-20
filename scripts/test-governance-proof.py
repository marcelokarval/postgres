"""Executable positive and negative governance scenarios (disposable Git fixtures)."""
import copy
import json
import runpy
import unittest
from pathlib import Path

progress = runpy.run_path(str(Path(__file__).with_name("test-progress.py")))
Base = progress["ProgressTests"]


class GovernanceProof(Base):
    # The IDs in each test make the scenario evidence searchable and runnable.
    def test_BR_DONE_OK_EX(self):
        record = self.fixture()
        self.assertEqual(self.evaluate()[progress["FIRST"]]["state"], "DONE")  # BR-DONE-OK
        record["results"] = []
        with self.assertRaisesRegex(ValueError, "coverage"):  # BR-DONE-EX
            self.evaluate()

    def test_BR_REVIEW_OK_EX(self):
        record = self.fixture()
        self.evaluate()  # BR-REVIEW-OK
        (self.root.parent / "reviewed.txt").write_text("changed after review")
        with self.assertRaisesRegex(ValueError, "worktree drift"):  # BR-REVIEW-EX
            self.evaluate()

    def test_BR_SEMANTIC_OK_EX(self):
        check = progress["coverage"]["check"]
        check(self.root)  # BR-SEMANTIC-OK
        path = next(self.root.glob("changes/*/specs/*/spec.md"))
        path.write_text(path.read_text().replace("**WHEN**", "**WHEN** altered", 1))
        with self.assertRaises(ValueError):  # BR-SEMANTIC-EX
            check(self.root)

    def test_BR_SCOPECHANGE_OK_EX(self):
        check = progress["coverage"]["check"]
        check(self.root)  # BR-SCOPECHANGE-OK
        path = self.root / "coverage/scope.json"
        scope = json.loads(path.read_text())
        scope.pop(next(iter(scope)))
        path.write_text(json.dumps(scope))
        with self.assertRaisesRegex(ValueError, "Scope changed"):  # BR-SCOPECHANGE-EX
            check(self.root)

    def test_BR_EVIDENCE_OK_EX(self):
        record = self.fixture()
        record["state"] = "IN_PROGRESS"
        self.path.write_text(self.path.read_text().replace("[x] 1.1 ", "[ ] 1.1 "))
        self.assertEqual(self.evaluate()[progress["FIRST"]]["state"], "IN_PROGRESS")  # BR-EVIDENCE-OK
        record["state"] = "DONE"
        record["results"][0]["status"] = "BLOCKED"
        with self.assertRaisesRegex(ValueError, "failed or blocked"):  # BR-EVIDENCE-EX
            self.evaluate()

    def test_BR_AGENTROLE_OK_EX(self):
        record = self.fixture()
        self.evaluate()  # BR-AGENTROLE-OK
        record["reviews"][0]["model"] = "other model"
        with self.assertRaisesRegex(ValueError, "designated review model"):
            self.evaluate()
        record["reviews"][0]["model"] = "Sol 6.2"
        for name in ("author", "reviewer2"):
            record["reviews"][0]["reviewer"] = name
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "independent"):
                self.evaluate()  # BR-AGENTROLE-EX

    def test_BR_AGENTPROOF_OK_EX(self):
        record = self.fixture()
        self.evaluate()  # BR-AGENTPROOF-OK
        for field, bad in (("commit", "0" * 40), ("verdict", "REJECTED"),
                           ("results_sha256", "0" * 64), ("scope_sha256", "0" * 64)):
            old = record["reviews"][1][field]
            record["reviews"][1][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):  # BR-AGENTPROOF-EX
                self.evaluate()
            record["reviews"][1][field] = old
        record["reviews"] = record["reviews"][:1]
        with self.assertRaisesRegex(ValueError, "two reviews"):
            self.evaluate()

    def test_legacy_snapshots_cannot_be_forged(self):
        gate = progress["gate"]
        records = gate["read"](gate["ROOT"] / "coverage/progress.json")
        self.assertEqual(len(records), 16)
        self.assertTrue(all(gate["LEGACY"].get(k) == gate["digest"](v) for k, v in records.items()))
        modified = copy.deepcopy(records[progress["FIRST"]])
        modified["owner"] = "another author"
        self.assertNotEqual(gate["LEGACY"][progress["FIRST"]], gate["digest"](modified))


if __name__ == "__main__":
    unittest.main()
