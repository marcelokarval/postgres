"""Regression tests for the Wave 0.1 documentation gate."""
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

gate = runpy.run_path(str(Path(__file__).with_name("check-spec-coverage.py")))


class CoverageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "openspec"
        shutil.copytree(gate["ROOT"], self.root)
        # Test structural defects independently of the clone's Git ancestry.
        (self.root / "coverage/progress.json").write_text("{}")
        for task_file in self.root.glob("changes/**/tasks.md"):
            task_file.write_text(task_file.read_text().replace("[x]", "[ ]").replace("[X]", "[ ]"))
        base = self.root / "changes/enforce-domain-invariants"
        if not base.exists():
            base = next((self.root / "changes/archive").glob("*-enforce-domain-invariants"))
        self.spec = base / "specs/domain-invariants/spec.md"
        self.tasks = base / "tasks.md"

    def reject(self, file, old, new):
        text = file.read_text()
        self.assertIn(old, text)
        file.write_text(text.replace(old, new, 1))
        with self.assertRaises(ValueError):
            gate["check"](self.root)

    def test_baseline(self):
        gate["check"](self.root)

    def test_missing_rule(self):
        self.reject(self.spec, "### Requirement: BR-SD01", "### Removed: BR-SD01")

    def test_missing_exception(self):
        self.reject(self.spec, "#### Scenario: BR-SD02-EX", "Removed")

    def test_wrong_source(self):
        self.reject(self.spec, "Origem `DDL-02`", "Origem `AI-01`")

    def test_empty_result(self):
        self.reject(self.spec, "- **THEN**", "- **EMPTY**")

    def test_duplicate(self):
        self.reject(self.spec, "Requirement: BR-SD02 ", "Requirement: BR-SD01 ")

    def test_orphan(self):
        self.reject(self.tasks, "[BR-SD03]", "[BR-OTHER]")

    def test_scope_reduction(self):
        self.reject(self.root / "coverage/scope.json", "BR-SD04", "removed")

    def test_stale_matrix(self):
        self.reject(self.root / "coverage/matrix.md", "BR-SD05", "deleted")

    def test_semantic_text_drift(self):
        self.reject(self.spec, "restauração autorizada confirma", "restauração não autorizada confirma")

    def test_decision_drift(self):
        self.reject(self.root / "coverage/decisions.json", "restaurar inativo", "restaurar ativo")

    def test_decision_document_drift(self):
        self.reject(self.root / "coverage/decisions.md", "restaurar inativo", "restaurar ativo")

    def test_historical_catalog_drift(self):
        self.reject(self.root / "coverage/scope-v1.json", "BR-SD01", "BR-REMOVED")

    def test_review_missing(self):
        self.reject(self.root / "coverage/semantic-review.json", '"BR-SD01":', '"BR-REMOVED":')

    def test_phase_drift(self):
        self.reject(self.tasks, "Fase 1; decisões", "Fase 5; decisões")

    def test_false_runtime_claim(self):
        self.reject(self.root / "coverage/semantic-review.json", '"PENDING"', '"PASS"')

    def test_completion_requires_evidence(self):
        self.tasks.write_text(self.tasks.read_text().replace("[ ]", "[x]", 1))
        with self.assertRaises(ValueError):
            gate["check"](self.root)


if __name__ == "__main__":
    unittest.main()
