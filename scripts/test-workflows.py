"""Exercise workflow policy against disposable copies of the fork CI."""
import json
import os
import subprocess
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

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

    def test_hosted_nix_resource_policy(self):
        action = yaml.safe_load((ROOT / ".github/actions/nix-install-ephemeral/action.yml").read_text())
        steps = action["runs"]["steps"]
        swap, install = steps[0]["run"], steps[1]["run"]
        for guard in ("GITHUB_ACTIONS", "PG18_RUNNER_ENV", "github-hosted", "RUNNER_OS", "Linux",
                      "swapon --show", "grep -Fxq", "test -e", "df -Pk", "2 * 1024 * 1024",
                      "RUNNER_TEMP", "set -o noclobber", "umask 077", "dd if=/dev/zero", "mkswap", "swapon", "trap cleanup ERR"):
            self.assertIn(guard, swap)
        self.assertEqual(steps[0]["env"]["PG18_RUNNER_ENV"], "${{ runner.environment }}")
        self.assertEqual(steps[0]["if"], "${{ github.job == 'pg18-build' || github.job == 'pg18-checks' || github.job == 'pg18-docker-runtime' }}")
        self.assertIn("pg18-build|pg18-checks|pg18-docker-runtime", install)
        self.assertNotIn("swapoff", swap)
        self.assertIn("max-jobs = 1", install)
        self.assertIn("cores = 1", install)
        for step in (swap, install):
            subprocess.run(["bash", "-n"], input=step, text=True, check=True)

    def test_swap_fallback_space_and_runner_guard(self):
        action = yaml.safe_load((ROOT / ".github/actions/nix-install-ephemeral/action.yml").read_text())
        script = action["runs"]["steps"][0]["run"]
        # Use a nonexistent mount in the fixture and intercept privileged operations.
        script = script.replace("swap_dir=/mnt", f"swap_dir={self.root}/missing-mount")
        fake = self.root / "bin"
        fake.mkdir()
        calls = self.root / "swap-calls"
        commands = {
            "sudo": 'exec "$@"',
            "swapon": 'if [[ "$1" == --show=* ]]; then exit 0; fi; printf "swapon %s\\n" "$*" >> "$CALLS"',
            "df": 'printf "Filesystem 1024-blocks Used Available Capacity Mounted\\nmock 50000000 0 %s 0%% /\\n" "$AVAILABLE"',
            "dd": 'printf "dd %s\\n" "$*" >> "$CALLS"',
            "mkswap": 'printf "mkswap %s\\n" "$*" >> "$CALLS"',
        }
        for name, body in commands.items():
            path = fake / name
            path.write_text("#!/usr/bin/env bash\n" + body + "\n")
            path.chmod(0o755)
        env = os.environ.copy()
        env.update(PATH=f"{fake}:{env['PATH']}", GITHUB_ACTIONS="true", PG18_RUNNER_ENV="github-hosted",
                   RUNNER_OS="Linux", RUNNER_TEMP=str(self.root), CALLS=str(calls), AVAILABLE="50000000")
        result = subprocess.run(["bash", "-c", script], env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        swap_file = self.root / "pg18-nix-swapfile"
        self.assertTrue(swap_file.exists())
        self.assertEqual(swap_file.stat().st_mode & 0o777, 0o600)
        self.assertIn(f"of={swap_file}", calls.read_text())
        swap_file.unlink()
        env["AVAILABLE"] = "1"
        result = subprocess.run(["bash", "-c", script], env=env, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Insufficient space", result.stderr)
        self.assertFalse(swap_file.exists())
        env["PG18_RUNNER_ENV"] = "self-hosted"
        result = subprocess.run(["bash", "-c", script], env=env, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("restricted", result.stdout)

    def test_unclassified(self):
        (self.workflows / "extra.yaml").touch()
        with self.assertRaisesRegex(ValueError, "Unclassified"):
            check(self.root)


class PG18PhaseTests(unittest.TestCase):
    """Run the real dispatcher with command doubles; never invoke Nix or Docker."""

    GROUPS = {
        "checks-extensions": {"ext-pg_jsonschema", "ext-pgaudit", "ext-vector", "ext-pg_cron", "ext-pg_net"},
        "checks-pgmq": {"ext-pgmq"},
        "checks-postgis": {"ext-postgis"},
        "checks-packages": {"psql_18", "psql_18_slim", "postgresql_18_debug", "postgresql_18_src"},
    }

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.calls = self.tmp / "calls"
        # Every external command invoked by the dispatcher is intercepted, including
        # source auditing. Preserve ordinary core utilities through the normal PATH.
        for command in ("nix", "docker", "python3"):
            double = self.bin / command
            double.write_text('''#!/usr/bin/env bash
printf '%s\n' "${0##*/} $*" >> "$PG18_TEST_CALLS"
printf 'double output: %s\n' "$*"
if [[ -n "${PG18_TEST_FAIL:-}" && "$*" == *"$PG18_TEST_FAIL"* ]]; then exit 42; fi
''')
            double.chmod(0o755)

    def run_phase(self, phase, fail=""):
        self.calls.write_text("")
        log_dir = self.tmp / phase
        env = os.environ.copy()
        env.update(PATH=f"{self.bin}:{env['PATH']}", PG18_TEST_CALLS=str(self.calls), PG18_TEST_FAIL=fail)
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/validate-pg18.sh"), "--phase", phase,
             "--skip-docker-build", "--skip-docker-test", "--log-dir", str(log_dir)],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30,
        )
        calls = self.calls.read_text().splitlines()
        return result, calls, log_dir

    def test_split_checks_are_disjoint_and_exact(self):
        observed = []
        for phase, expected in self.GROUPS.items():
            with self.subTest(phase=phase):
                result, calls, log_dir = self.run_phase(phase)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                prefix = "nix build .#checks.x86_64-linux."
                self.assertTrue(all(call.startswith(prefix) and call.endswith(" -L") for call in calls), calls)
                checks = [call[len(prefix):-3] for call in calls]
                self.assertEqual(len(checks), len(expected), calls)
                self.assertEqual(set(checks), expected)
                observed.extend(checks)
                logs = list(log_dir.glob("*.log"))
                self.assertEqual(len(logs), len(expected))
                self.assertTrue(all("double output:" in log.read_text() for log in logs))
                summary = (log_dir / "summary.txt").read_text()
                self.assertEqual(summary.count("START "), len(expected))
                self.assertEqual(summary.count("DONE  "), len(expected))
        self.assertEqual(len(observed), 11)
        self.assertEqual(len(set(observed)), 11)

    def test_checks_aggregate_matches_split(self):
        result, calls, _ = self.run_phase("checks")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        prefix = "nix build .#checks.x86_64-linux."
        self.assertTrue(all(call.startswith(prefix) and call.endswith(" -L") for call in calls), calls)
        checks = [call[len(prefix):-3] for call in calls]
        self.assertEqual(len(checks), 11)
        self.assertEqual(set(checks), set().union(*self.GROUPS.values()))

    def test_all_preserves_sources_builds_and_every_check(self):
        result, calls, _ = self.run_phase("all")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(calls[:3], ["python3 scripts/check-pg18-sources.py",
                                     "nix build .#psql_18/bin -L",
                                     "nix build .#psql_18_slim/bin -L"])
        expected = {f"nix build .#checks.x86_64-linux.{check} -L"
                    for check in set().union(*self.GROUPS.values())}
        self.assertEqual(len(calls), 14)
        self.assertEqual(set(calls[3:]), expected)

    def test_nix_failure_collects_diagnostics_without_masking_exit(self):
        journal = self.bin / "journalctl"
        journal.write_text("#!/usr/bin/env bash\necho 'Killed process test'\nexit 1\n")
        journal.chmod(0o755)
        result, calls, log_dir = self.run_phase("checks-pgmq", "ext-pgmq")
        self.assertEqual(result.returncode, 42, result.stdout + result.stderr)
        self.assertEqual(len(calls), 1)
        diagnostics = (log_dir / "05-ext-pgmq-nix-diagnostics.txt").read_text()
        self.assertIn("Killed process test", diagnostics)
        summary = (log_dir / "summary.txt").read_text()
        self.assertIn("exit_code=42", summary)
        self.assertNotIn("finished successfully", summary)

    def test_failure_propagates_and_does_not_run_later_checks(self):
        result, calls, log_dir = self.run_phase("checks-extensions", "ext-pgaudit")
        self.assertEqual(result.returncode, 42, result.stdout + result.stderr)
        self.assertEqual(len(calls), 2, calls)
        summary = (log_dir / "summary.txt").read_text()
        self.assertIn("FAIL", summary)
        self.assertIn("exit_code=42", summary)
        self.assertNotIn("finished successfully", summary)
        self.assertTrue(any("ext-pgaudit" in p.read_text() for p in log_dir.glob("*.log")))

    def test_workflow_gates_matrices_logs_and_cache(self):
        config = yaml.load((ROOT / ".github/workflows/pg18-validation.yml").read_text(),
                           Loader=yaml.BaseLoader)
        jobs = config["jobs"]
        source, build, checks, docker = (jobs[name] for name in
            ("pg18-sources", "pg18-build", "pg18-checks", "pg18-docker-runtime"))
        self.assertEqual(set(docker["needs"]), {"pg18-sources", "pg18-build", "pg18-checks"})
        self.assertEqual(docker["if"], "${{ github.event_name != 'workflow_dispatch' || inputs.docker_test }}")
        self.assertNotIn("continue-on-error", docker)
        self.assertEqual(build["needs"], "pg18-sources")
        self.assertEqual(checks["needs"], "pg18-sources")
        self.assertEqual(build["strategy"]["matrix"]["phase"], ["full", "slim"])
        self.assertEqual(checks["strategy"]["matrix"]["phase"], list(self.GROUPS))
        for job in (source, build, checks):
            self.assertNotIn("continue-on-error", job)
            steps = job["steps"]
            validation = next(step for step in steps if step.get("id") == "validation")
            self.assertNotIn("continue-on-error", validation)
            self.assertNotIn("if", validation)
            self.assertIn("--skip-docker-build --skip-docker-test", validation["run"])
            upload = next(step for step in steps if step.get("uses", "").startswith("actions/upload-artifact@"))
            self.assertEqual(upload["if"], "${{ always() && steps.validation.outcome != 'skipped' }}")
            self.assertEqual(upload["with"]["path"], "tmp/pg18-validation/")
        self.assertIn("--phase sources", next(s for s in source["steps"] if s.get("id") == "validation")["run"])
        keys = []
        for job in (build, checks):
            self.assertEqual(job["strategy"]["fail-fast"], "false")
            steps = job["steps"]
            self.assertIn("--phase ${{ matrix.phase }}", next(s for s in steps if s.get("id") == "validation")["run"])
            upload = next(s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@"))
            self.assertIn("${{ matrix.phase }}", upload["with"]["name"])
            restore = next(s for s in steps if s.get("id") == "cache_restore")
            save = next(s for s in steps if s.get("id") == "cache_save")
            self.assertEqual(restore["continue-on-error"], "true")
            self.assertEqual(save["continue-on-error"], "true")
            self.assertIn("success()", save["if"])
            self.assertEqual(restore["with"]["primary-key"], save["with"]["primary-key"])
            key = save["with"]["primary-key"]
            for token in ("${{ matrix.phase }}", "${{ github.run_id }}", "${{ github.run_attempt }}", "hashFiles('flake.lock')"):
                self.assertIn(token, key)
            self.assertIn("restore-prefixes-first-match", restore["with"])
            keys.extend(key.replace("${{ matrix.phase }}", phase) for phase in job["strategy"]["matrix"]["phase"])
        self.assertEqual(len(keys), len(set(keys)))
        docker_steps = docker["steps"]
        self.assertTrue(any("scripts/validate-pg18.sh --skip-nix-builds" in s.get("run", "") for s in docker_steps))
        upload = next(s for s in docker_steps if s.get("uses", "").startswith("actions/upload-artifact@"))
        self.assertEqual(upload["if"], "always()")
        self.assertIn("tmp/pg18-validation/", upload["with"]["path"])

    def test_full_slim_and_sources_stay_separate(self):
        for phase, command in (("full", "nix build .#psql_18/bin -L"),
                               ("slim", "nix build .#psql_18_slim/bin -L"),
                               ("sources", "python3 scripts/check-pg18-sources.py")):
            with self.subTest(phase=phase):
                result, calls, _ = self.run_phase(phase)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(calls, [command])


if __name__ == "__main__":
    unittest.main()
