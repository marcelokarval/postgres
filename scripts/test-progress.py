"""Exercise progress gates in disposable copies with synthetic evidence."""
import hashlib
import json
import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

gate = runpy.run_path(str(Path(__file__).with_name("check-progress.py")))
coverage = runpy.run_path(str(Path(__file__).with_name("check-spec-coverage.py")))
GOV = gate["GOV"]
FIRST = GOV + "/1.1"


class ProgressTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "openspec"
        shutil.copytree(gate["ROOT"], self.root)
        (self.root / "coverage/progress.json").write_text("{}")
        for path in self.root.glob("changes/**/tasks.md"):
            path.write_text(path.read_text().replace("[x]", "[ ]").replace("[X]", "[ ]"))
        self.tasks = gate["plan"](self.root)
        self.path = self.root / "changes" / GOV / "tasks.md"
        if not self.path.exists():
            self.path = next((self.root / "changes/archive").glob("*-" + GOV + "/tasks.md"))
        self.records = {}
        self.file = self.root / "coverage/progress.json"

    def fixture(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.root.parent).decode().strip()
        git("init", "-q")
        (self.root.parent / "reviewed.txt").write_text("reviewed source")
        git("add", "reviewed.txt")
        git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "fixture")
        sha = git("rev-parse", "HEAD")
        artifact = self.root / "evidence/proof.txt"
        artifact.parent.mkdir(exist_ok=True)
        artifact.write_text("synthetic evidence")
        record = dict(state="DONE", owner="author", reviewer="reviewer", commit=sha,
                      reviewed_commit=sha, verdict="APPROVED", fingerprint=self.tasks[FIRST]["fingerprint"],
                      results=[dict(case=FIRST, level="T0", status="PASS", environment="fixture",
                                    command="test", expected="ok", observed="ok", artifact="proof.txt",
                                    sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())])
        record.pop("reviewer")
        record.pop("reviewed_commit")
        record.pop("verdict")
        record["scope"] = {"reviewed.txt": hashlib.sha256(b"reviewed source").hexdigest()}
        record["executor"] = dict(name="author", model="Terra 6.1", effort="high", worktree="fixture")
        record["reservation"] = dict(owner="author", worktree="fixture", phase="before-implementation",
                                     paths=sorted(record["scope"]))
        record["reviews"] = [dict(kind=kind, reviewer=name, model="Sol 6.2", effort="high",
                                  verdict="APPROVED", commit=sha,
                                  fingerprint=record["fingerprint"],
                                  results_sha256=gate["digest"](record["results"]),
                                  scope_sha256=gate["digest"](record["scope"]),
                                  cases=[dict(case=r["case"], level=r["level"], verdict="APPROVED")
                                         for r in record["results"]])
                             for kind, name in (("technical", "reviewer1"), ("semantic", "reviewer2"))]
        self.records[FIRST] = record
        self.path.write_text(self.path.read_text().replace("[ ] 1.1 ", "[x] 1.1 "))
        return record

    def evaluate(self):
        self.file.write_text(json.dumps(self.records))
        return gate["evaluate"](self.root)

    def test_initial(self):
        tasks = self.evaluate()
        self.assertEqual([k for k, v in tasks.items() if v["state"] == "READY"], [FIRST])
        self.assertEqual(len(tasks), 254)

    def test_all_checked(self):
        for path in self.root.glob("changes/**/tasks.md"):
            path.write_text(path.read_text().replace("[ ]", "[x]"))
        with self.assertRaisesRegex(ValueError, "checkbox"):
            self.evaluate()

    def test_note_conflict(self):
        path = self.root / "coverage/semantic-review.json"
        data = json.loads(path.read_text())
        data["rules"]["BR-SD08"]["review_note"] = "Restaurar ativo"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "review note"):
            coverage["check"](self.root)

    def test_valid_completion(self):
        self.fixture()
        tasks = self.evaluate()
        self.assertEqual(tasks[FIRST]["state"], "DONE")
        self.assertEqual(tasks[GOV + "/1.2"]["state"], "READY")

    def test_milestones(self):
        self.assertIn(GOV + "/1.3", self.tasks[gate["LAB"] + "/1.1"]["requires"])
        self.assertIn(GOV + "/1.3", self.tasks[gate["API"] + "/1.1"]["requires"])
        self.assertIn(gate["API"] + "/3.1", self.tasks[gate["EVENT"] + "/1.1"]["requires"])
        self.assertTrue(any(d.startswith(gate["EVENT"] + "/")
                            for d in self.tasks[gate["API"] + "/1.3"]["requires"]))

    def test_pre_transport_contract_evidence(self):
        api = gate["API"]
        milestone = self.tasks[api + "/3.1"]
        self.assertEqual(milestone["levels"], ["T0"])
        for rule in ("EXISTENCE", "EXISTSCOPE", "EXISTLIFE", "FIXTURECAT", "PYDVALID", "SDKDRIFT"):
            for case in ("OK", "EX"):
                self.assertIn(f"BR-{rule}-{case}", milestone["cases"])
        self.assertEqual(len(milestone["cases"]), 15)
        for rule in ("PARITY", "ASYNC", "GEN"):
            for case in ("OK", "EX"):
                self.assertNotIn(f"BR-{rule}-{case}", milestone["cases"])
        self.assertEqual(self.tasks[api + "/4.28"]["levels"], ["T0", "T2"])

    def test_late_start(self):
        key = GOV + "/1.2"
        self.records[key] = dict(state="IN_PROGRESS", owner="A", fingerprint=self.tasks[key]["fingerprint"])
        with self.assertRaisesRegex(ValueError, "dependencies"):
            self.evaluate()

    def test_invalid_completion(self):
        record = self.fixture()
        for key, value in [("reviews", []), ("commit", "0"*40), ("results", []),
                           ("fingerprint", "old")]:
            original = record[key]
            record[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.evaluate()
            record[key] = original
        for key, value in [("status", "BLOCKED"), ("artifact", "../README.md"),
                           ("sha256", "stale"), ("level", "T1")]:
            result = record["results"][0]
            original = result[key]
            result[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.evaluate()
            result[key] = original


if __name__ == "__main__":
    unittest.main()
