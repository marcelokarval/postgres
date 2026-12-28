"""Executable positive and negative governance scenarios (disposable Git fixtures)."""
import copy
import hashlib
import re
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
        original = self.root / "changes" / progress["GOV"]
        archive = self.root / "changes/archive"
        archive.mkdir(exist_ok=True)
        original.rename(archive / ("2026-01-01-" + progress["GOV"]))
        with self.assertRaisesRegex(ValueError, "archive with open tasks"):
            self.evaluate()

    def test_BR_REVIEW_OK_EX(self):
        record = self.fixture()
        self.evaluate()  # BR-REVIEW-OK
        cases = record["reviews"][0]["cases"]
        record["reviews"][0]["cases"] = []
        with self.assertRaisesRegex(ValueError, "review scenario coverage"):
            self.evaluate()
        record["reviews"][0]["cases"] = cases
        (self.root.parent / "reviewed.txt").write_text("changed after review")
        with self.assertRaisesRegex(ValueError, "worktree drift"):  # BR-REVIEW-EX
            self.evaluate()

    def test_BR_SEMANTIC_OK_EX(self):
        check = progress["coverage"]["check"]
        check(self.root)  # BR-SEMANTIC-OK
        scope = json.loads((self.root / "coverage/scope.json").read_text())
        entry = scope["BR-MAP"]
        path = self.root / "changes" / entry[3] / "specs" / entry[4] / "spec.md"
        body = path.read_text()
        match = re.search(r"^### Requirement: BR-MAP\b.*?(?=^### Requirement: |\Z)", body, re.M | re.S)
        self.assertIsNotNone(match)
        block = match.group()
        altered = block.replace("**WHEN**", "**WHEN** altered", 1)
        self.assertNotEqual(block, altered)
        path.write_text(body[:match.start()] + altered + body[match.end():])
        with self.assertRaisesRegex(ValueError, "BR-MAP stale semantic review"):  # BR-SEMANTIC-EX
            check(self.root)

    def test_BR_SCOPECHANGE_OK_EX(self):
        check = progress["coverage"]["check"]
        coverage_globals = check.__globals__
        original_pin = coverage_globals["PIN"]
        self.addCleanup(coverage_globals.__setitem__, "PIN", original_pin)
        check(self.root)
        scope_path = self.root / "coverage/scope.json"
        scope = json.loads(scope_path.read_text())
        spec = self.root / "changes/add-platform-baseline/specs/platform-governance/spec.md"
        body = spec.read_text()
        block = re.search(r"^### Requirement: BR-MAP\b.*?(?=^### Requirement: |\Z)", body, re.M | re.S).group()
        new_block = block.replace("BR-MAP", "BR-TESTNEW")
        spec.write_text(body.rstrip() + "\n\n" + new_block.strip() + "\n")
        scope["BR-TESTNEW"] = list(scope["BR-MAP"])
        scope["BR-TESTNEW"][5] = "4.16"
        scope_path.write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n")
        # Simulate ratification of the expanded scope; production pins remain immutable.
        coverage_globals["PIN"] = hashlib.sha256(scope_path.read_bytes()).hexdigest()
        reviews_path = self.root / "coverage/semantic-review.json"
        reviews = json.loads(reviews_path.read_text())
        reviews["rules"]["BR-TESTNEW"] = copy.deepcopy(reviews["rules"]["BR-MAP"])
        reviews["rules"]["BR-TESTNEW"]["sha256"] = hashlib.sha256(new_block.strip().encode()).hexdigest()
        reviews["rules"]["BR-TESTNEW"]["disposition"] = "added"
        reviews_path.write_text(json.dumps(reviews, ensure_ascii=False, indent=2))
        tasks = self.path.read_text()
        original_row = re.search(r"(?m)^- \[ \] 4\.1 \[BR-MAP\].*$", tasks).group()
        new_row = original_row.replace("4.1 ", "4.16 ", 1).replace("BR-MAP", "BR-TESTNEW")
        self.path.write_text(tasks.replace(original_row, original_row + "\n" + new_row, 1))
        with self.assertRaisesRegex(ValueError, "Stale matrix"):
            check(self.root)
        check(self.root, write=True)  # BR-SCOPECHANGE-OK: scope, review and matrix grow together
        self.assertIn("BR-TESTNEW", (self.root / "coverage/matrix.md").read_text())
        scope.pop("BR-MAP")
        scope_path.write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n")
        coverage_globals["PIN"] = hashlib.sha256(scope_path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "Original mapping removed or changed"):
            check(self.root)  # BR-SCOPECHANGE-EX: repinning does not authorize removal

    def test_BR_EVIDENCE_OK_EX(self):
        check = progress["coverage"]["check"]
        check(self.root)
        reviewed = json.loads((self.root / "coverage/semantic-review.json").read_text())
        self.assertTrue(reviewed["rules"])
        self.assertEqual(reviewed["functional_evidence"], "PENDING")
        self.records[progress["FIRST"]] = dict(state="IN_PROGRESS", owner="author",
            fingerprint=self.tasks[progress["FIRST"]]["fingerprint"])
        self.assertEqual(self.evaluate()[progress["FIRST"]]["state"], "IN_PROGRESS")
        self.assertNotIn("results", self.records[progress["FIRST"]])  # BR-EVIDENCE-OK
        self.records[progress["FIRST"]]["state"] = "DONE"
        with self.assertRaises(ValueError):  # BR-EVIDENCE-EX: no runtime proof
            self.evaluate()

    def test_BR_AGENTROLE_OK_EX(self):
        record = self.fixture()
        self.evaluate()  # BR-AGENTROLE-OK
        for field, value in (("model", "other"), ("effort", "low"), ("worktree", "")):
            old = record["executor"][field]
            record["executor"][field] = value
            with self.assertRaises(ValueError):
                self.evaluate()
            record["executor"][field] = old
        record["reservation"]["phase"] = "after-implementation"
        with self.assertRaisesRegex(ValueError, "reservation"):
            self.evaluate()
        record["reservation"]["phase"] = "before-implementation"
        record["reservation"]["paths"] = []
        with self.assertRaisesRegex(ValueError, "reservation paths"):
            self.evaluate()
        record["reservation"]["paths"] = ["outside-scope"]
        with self.assertRaisesRegex(ValueError, "reservation paths"):
            self.evaluate()
        record["reservation"]["paths"] = sorted(record["scope"])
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
        self.assertEqual(len(gate["LEGACY"]), 16)
        for key, value in records.items():
            if key in gate["LEGACY"] and "reviews" not in value:
                self.assertEqual(gate["LEGACY"][key], gate["digest"](value))
        modified = copy.deepcopy(records[progress["FIRST"]])
        modified["owner"] = "another author"
        self.assertNotEqual(gate["LEGACY"][progress["FIRST"]], gate["digest"](modified))


if __name__ == "__main__":
    unittest.main()
