"""Exercise workflow policy against disposable copies of the fork CI."""
import ast
import hashlib
import gzip
import json
import os
import re
import subprocess
import runpy
import shutil
import tempfile
import textwrap
import unittest
from unittest import mock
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

    def test_ddl_proof_runs_vanilla_and_requires_geo_pass(self):
        workflow = yaml.load((ROOT / ".github/workflows/openspec-coverage.yml").read_text(), Loader=yaml.BaseLoader)
        job = workflow["jobs"]["ddl-pg18-proof"]
        self.assertEqual(job["strategy"]["matrix"]["variant"], ["vanilla", "geo"])
        build, run = job["steps"][1:3]
        for text in ("FROM postgres:18.7-bookworm", "ARG WITH_POSTGIS=0", "postgresql-18-postgis-3",
                     "matrix.variant == 'geo'"):
            self.assertIn(text, build["run"])
        for text in ("set -o pipefail", "bash scripts/run-ddl-pg18-proof.sh", "| tee /tmp/ddl-pg18-proof.log",
                     '"${{ matrix.variant }}" == geo',
                     "grep -Fx 'PASS PostGIS SystemArea replay, SRID, rejection and spatial index eligibility'"):
            self.assertIn(text, run["run"])
        marker = "PASS PostGIS SystemArea replay, SRID, rejection and spatial index eligibility"
        for output, expected in ((marker + "\n", 0), ("UNVERIFIED PostGIS\n", 1),
                                 (marker + " extra\n", 1)):
            result = subprocess.run(["grep", "-Fx", marker], input=output, text=True, capture_output=True)
            self.assertEqual(result.returncode, expected)
        result = subprocess.run(["bash", "-o", "pipefail", "-c", "exit 42 | tee /dev/null"], capture_output=True)
        self.assertEqual(result.returncode, 42)

    def test_self_hosted_manual_legacy_and_fail_closed_preflight(self):
        workflow = yaml.load((ROOT / ".github/workflows/pg18-validation-self-hosted.yml").read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(workflow["on"]), {"workflow_dispatch"})
        inputs = workflow["on"]["workflow_dispatch"]["inputs"]
        self.assertEqual(inputs["legacy_regression"]["default"], "false")
        job = workflow["jobs"]["pg18-validation"]
        self.assertEqual(job["env"]["PG18_LOG_DIR"], "tmp/pg18-validation/${{ github.run_id }}-${{ github.run_attempt }}")
        nix_step = next(step for step in job["steps"] if step.get("name") == "Run PG18 build/check validation")
        docker_step = next(step for step in job["steps"] if step.get("name") == "Run PG18 Dockerfile-18 validation")
        self.assertIn('--log-dir "$PG18_LOG_DIR/nix"', nix_step["run"])
        self.assertIn('--log-dir "$PG18_LOG_DIR/docker"', docker_step["run"])
        upload = next(step for step in job["steps"] if step.get("name") == "Upload validation logs")
        self.assertIn('!tmp/pg18-validation/${{ github.run_id }}-${{ github.run_attempt }}/**/*-nix-diagnostics.txt', upload["with"]["path"])
        legacy = next(step for step in job["steps"] if step.get("name") == "Run opt-in legacy extension checks")
        self.assertEqual(legacy["if"], "${{ inputs.legacy_regression }}")
        self.assertIn("set -euo pipefail", legacy["run"])
        for check_name in ("ext-pgmq", "ext-postgis"):
            self.assertIn(".#checks.x86_64-linux." + check_name, legacy["run"])
        self.assertLess(next(i for i, step in enumerate(job["steps"]) if step.get("name") == "Preflight dedicated host"),
                        next(i for i, step in enumerate(job["steps"]) if step.get("name") == "Run PG18 build/check validation"))
        action = yaml.safe_load((ROOT / ".github/actions/nix-install-self-hosted/action.yml").read_text())
        script = action["runs"]["steps"][0]["run"]
        for guard in ("nix (Nix) 2.34.6", "system-features", "'kvm'", "nix', 'store', 'ping",
                      "nix', 'eval', '--offline'", "fcntl.ioctl", "disk_free < min_disk",
                      "memory < min_memory", "cpus < min_cpus", "Docker daemon unavailable"):
            self.assertIn(guard, script)
        code = script.split("python3 - <<'PYTHON'\n", 1)[1].rsplit("\nPYTHON", 1)[0]
        tree = ast.parse(code)
        funcs = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in {"fail", "number"}]
        import sys
        scope = {"sys": sys, "os": os}
        exec(compile(ast.Module(body=funcs, type_ignores=[]), "preflight", "exec"), scope)
        for value, expected in (("4", 4), ("1", 1), ("1048576", 1048576)):
            with unittest.mock.patch.dict(os.environ, {"VALUE": value}):
                self.assertEqual(scope["number"]("VALUE"), expected)
        for value in ("", "0", "-1", "1.5", "1048577", "１２"):
            with self.subTest(value=value), unittest.mock.patch.dict(os.environ, {"VALUE": value}), self.assertRaises(SystemExit):
                scope["number"]("VALUE")

    def test_unclassified(self):
        (self.workflows / "extra.yaml").touch()
        with self.assertRaisesRegex(ValueError, "Unclassified"):
            check(self.root)


class PG18PhaseTests(unittest.TestCase):
    """Run the real dispatcher with command doubles; never invoke Nix or Docker."""

    GROUPS = {
        "checks-extensions": {"ext-pg_jsonschema", "ext-pgaudit", "ext-vector", "ext-pg_cron", "ext-pg_net"},
        "checks-pgmq": {"ext-pg18-pgmq"},
        "checks-postgis": {"ext-pg18-postgis"},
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
        result, calls, log_dir = self.run_phase("checks-pgmq", "ext-pg18-pgmq")
        self.assertEqual(result.returncode, 42, result.stdout + result.stderr)
        self.assertEqual(len(calls), 1)
        diagnostics = (log_dir / "05-ext-pg18-pgmq-nix-diagnostics.txt").read_text()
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
        self.assertEqual(set(checks["needs"]), {"pg18-sources", "pg18-build"})
        self.assertEqual(checks["if"], "${{ always() && !cancelled() && needs.pg18-sources.result == 'success' }}")
        self.assertEqual(build["strategy"]["matrix"]["phase"], ["full", "slim"])
        self.assertEqual(checks["strategy"]["matrix"]["phase"], list(self.GROUPS))
        for job in (source, build, checks):
            self.assertNotIn("continue-on-error", job)
            steps = job["steps"]
            validation = next(step for step in steps if step.get("id") == "validation")
            self.assertNotIn("continue-on-error", validation)
            self.assertNotIn("if", validation)
            self.assertIn("--skip-docker-build --skip-docker-test", validation["run"])
            upload = next(step for step in steps if step.get("uses", "").startswith("actions/upload-artifact@") and step.get("id") != "upload_seed")
            self.assertEqual(upload["if"], "${{ always() && steps.validation.outcome != 'skipped' }}")
            self.assertEqual(upload["with"]["path"], "tmp/pg18-validation/")
        self.assertIn("--phase sources", next(s for s in source["steps"] if s.get("id") == "validation")["run"])
        for job in (build, checks):
            self.assertEqual(job["strategy"]["fail-fast"], "false")
            steps = job["steps"]
            self.assertIn("--phase ${{ matrix.phase }}", next(s for s in steps if s.get("id") == "validation")["run"])
            upload = next(s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@") and s.get("id") != "upload_seed")
            self.assertIn("${{ matrix.phase }}", upload["with"]["name"])

        restore = next(s for s in build["steps"] if s.get("id") == "cache_restore")
        save = next(s for s in build["steps"] if s.get("id") == "cache_save")
        self.assertEqual(restore["continue-on-error"], "true")
        self.assertEqual(save["continue-on-error"], "true")
        key = save["with"]["primary-key"]
        self.assertEqual(restore["with"]["primary-key"], key)
        prefix = restore["with"]["restore-prefixes-first-match"]
        for token in ("v2", "${{ matrix.phase }}", "${{ runner.os }}", "hashFiles('flake.lock')"):
            self.assertIn(token, prefix)
        self.assertTrue(key.startswith(prefix), (key, prefix))
        self.assertNotIn("${{ github.run_id }}", prefix)
        self.assertNotIn("${{ github.run_attempt }}", prefix)
        self.assertIn("${{ github.run_id }}", key)
        self.assertIn("${{ github.run_attempt }}", key)
        self.assertIn("success()", save["if"])
        self.assertIn("github.event_name == 'pull_request'", save["if"])
        self.assertIn("github.ref == 'refs/heads/develop'", save["if"])
        self.assertIn("github.event_name == 'push'", save["if"])
        self.assertIn("github.event_name == 'workflow_dispatch'", save["if"])
        self.assertEqual(save["if"], "${{ success() && (github.event_name == 'pull_request' || (github.ref == 'refs/heads/develop' && (github.event_name == 'push' || github.event_name == 'workflow_dispatch'))) }}")
        self.assertIn("develop", config["on"]["push"]["branches"])
        self.assertIn("pull_request", config["on"])
        self.assertNotIn("pull_request_target", config["on"])

        for job, phase in ((checks, "full"),):
            steps = job["steps"]
            restore = next(s for s in steps if s.get("id") == "cache_restore")
            self.assertEqual(restore["continue-on-error"], "true")
            self.assertEqual(restore["with"]["primary-key"], key.replace("${{ matrix.phase }}", phase))
            self.assertNotIn("restore-prefixes-first-match", restore["with"])
            self.assertFalse(any("cache-nix-action/save@" in s.get("uses", "") for s in steps))
        self.assertEqual(docker["timeout-minutes"], "360")
        docker_steps = docker["steps"]
        validation = next(s for s in docker_steps if "scripts/validate-pg18.sh --skip-nix-builds" in s.get("run", ""))
        self.assertEqual(validation["env"]["PG18_DOCKER_SEED_SHA256"], "${{ needs.pg18-build.outputs.slim_seed_sha256 }}")
        upload = next(s for s in docker_steps if s.get("uses", "").startswith("actions/upload-artifact@"))
        self.assertEqual(upload["if"], "always()")
        self.assertIn("tmp/pg18-validation/", upload["with"]["path"])

    def test_docker_seed_exports_only_slim_closure_and_cleans_up(self):
        # Exercise the dispatcher with a local store double and capture the named
        # BuildKit context while it exists. No real Nix or Docker is invoked.
        scripts = {
            "nix": r'''printf 'nix %s\n' "$*" >> "$PG18_TEST_CALLS"
if [[ "$*" == "eval --raw .#psql_18_slim/bin.outPath" ]]; then
  [[ "$SEED_STATE" != eval_fail ]] || exit 44
  printf '/nix/store/slim-output\n'
else
  exit 90
fi''',
            "nix-store": r'''printf 'nix-store %s\n' "$*" >> "$PG18_TEST_CALLS"
case "$1" in
  --check-validity) [[ "$SEED_STATE" != missing ]] ;;
  --query) printf '/nix/store/dependency\n/nix/store/slim-output\n' ;;
  --export) [[ "$SEED_STATE" != export_fail ]] || exit 42; printf 'closure-data' ;;
  *) exit 91 ;;
esac''',
            "docker": r'''printf 'docker %s\n' "$*" >> "$PG18_TEST_CALLS"
for arg in "$@"; do
  if [[ "$arg" == pg18seed=* ]]; then
    dir=${arg#pg18seed=}
    printf '%s\n' "$dir" > "$SEED_CONTEXT"
    gzip -dc "$dir/seed.nix.gz" > "$SEED_CAPTURE"
    [[ ! -e "$dir/requisites" ]] || exit 92
  fi
done
[[ "$SEED_STATE" != docker_fail ]] || exit 43''',
            "df": r'''available=90000000
[[ "$SEED_STATE" != low_space ]] || available=1
printf 'Filesystem 1024-blocks Used Available Capacity Mounted\nmock 99999999 0 %s 0%% /\n' "$available"
''',
        }
        for name, script in scripts.items():
            path = self.bin / name
            path.write_text("#!/usr/bin/env bash\n" + script + "\n")
            path.chmod(0o755)
        context, capture = self.tmp / "context", self.tmp / "capture"
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
               "PG18_TEST_CALLS": str(self.calls), "PG18_DOCKER_NIX_SEED": "1",
               "SEED_CONTEXT": str(context), "SEED_CAPTURE": str(capture)}
        for state, expected in (("present", 0), ("missing", 0), ("low_space", 0),
                                ("export_fail", 42), ("docker_fail", 43), ("eval_fail", 44)):
            with self.subTest(state=state):
                self.calls.write_text("")
                context.unlink(missing_ok=True)
                capture.unlink(missing_ok=True)
                log_dir = self.tmp / ("docker-" + state)
                existing_seeds = set(Path("/tmp").glob("pg18-seed.*"))
                result = subprocess.run(
                    ["bash", str(ROOT / "scripts/validate-pg18.sh"), "--skip-nix-builds",
                     "--skip-docker-test", "--log-dir", str(log_dir)],
                    cwd=ROOT, env={**env, "SEED_STATE": state}, capture_output=True,
                    text=True, timeout=30)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                self.assertEqual(set(Path("/tmp").glob("pg18-seed.*")) - existing_seeds, set())
                calls = self.calls.read_text().splitlines()
                self.assertEqual(calls[0], "nix eval --raw .#psql_18_slim/bin.outPath")
                if state != "eval_fail":
                    self.assertIn("nix-store --check-validity /nix/store/slim-output", calls)
                if state in ("missing", "low_space"):
                    self.assertFalse(any("--export" in call or "--build-context" in call for call in calls))
                    self.assertIn("using cold build", result.stdout)
                elif state != "eval_fail":
                    self.assertIn("nix-store --query --requisites /nix/store/slim-output", calls)
                    self.assertIn("nix-store --export /nix/store/dependency /nix/store/slim-output", calls)
                if state in ("present", "docker_fail"):
                    self.assertEqual(capture.read_text(), "closure-data")
                    self.assertFalse(Path(context.read_text().strip()).exists())
                    self.assertTrue(any("--build-context pg18seed=" in call for call in calls))
                    self.assertTrue((log_dir / "14-docker-build.log").exists())
                if state in ("export_fail", "eval_fail"):
                    self.assertFalse(any(call.startswith("docker ") for call in calls))
                if expected:
                    self.assertNotIn("finished successfully", (log_dir / "summary.txt").read_text())

        dockerfile = (ROOT / "Dockerfile-18").read_text()
        self.assertIn("FROM scratch AS pg18seed", dockerfile)
        self.assertIn("--mount=type=bind,from=pg18seed,target=/pg18seed,ro", dockerfile)
        self.assertIn("gzip -dc /pg18seed/seed.nix.gz | nix-store --import", dockerfile)
        self.assertIn("set -o pipefail", dockerfile)

    def test_slim_seed_workflow_wires_id_digest_and_run_attempt(self):
        config = yaml.load((ROOT / ".github/workflows/pg18-validation.yml").read_text(), Loader=yaml.BaseLoader)
        build = config["jobs"]["pg18-build"]
        docker = config["jobs"]["pg18-docker-runtime"]
        self.assertEqual(build["outputs"]["slim_artifact_id"], "${{ steps.upload_seed.outputs.artifact-id }}")
        self.assertEqual(build["outputs"]["slim_seed_sha256"], "${{ steps.seed_sha.outputs.sha256 }}")
        steps = build["steps"]
        sha = next(s for s in steps if s.get("id") == "seed_sha")
        upload = next(s for s in steps if s.get("id") == "upload_seed")
        for step in (sha, upload):
            self.assertEqual(step["if"], "${{ matrix.phase == 'slim' }}")
        self.assertIn("sha256sum", sha["run"])
        self.assertEqual(upload["with"]["if-no-files-found"], "error")
        self.assertIn("${{ github.run_id }}", upload["with"]["name"])
        self.assertIn("${{ github.run_attempt }}", upload["with"]["name"])
        ds = docker["steps"]
        download = next(s for s in ds if s.get("uses", "").startswith("actions/download-artifact@"))
        self.assertEqual(download["with"]["artifact-ids"], "${{ needs.pg18-build.outputs.slim_artifact_id }}")
        self.assertFalse(any("cache-nix-action/restore@" in s.get("uses", "") for s in ds))
        metadata = next(s for s in ds if s.get("name") == "Validate slim seed metadata")
        verify = next(s for s in ds if s.get("name") == "Verify and import slim seed for runtime test")
        validation = next(s for s in ds if s.get("name") == "Run PG18 Dockerfile-18 validation")
        self.assertLess(ds.index(metadata), ds.index(download))
        self.assertLess(ds.index(download), ds.index(verify))
        self.assertLess(ds.index(verify), ds.index(validation))
        self.assertIn("sha256sum --check", verify["run"])
        self.assertLess(verify["run"].index("sha256sum --check"), verify["run"].index("--import"))
        self.assertIn("nix-store --check-validity", verify["run"])
        self.assertEqual(validation["env"]["PG18_DOCKER_SEED_SHA256"], "${{ needs.pg18-build.outputs.slim_seed_sha256 }}")

    def test_workflow_metadata_and_host_import_fail_closed(self):
        workflow = yaml.load((ROOT / ".github/workflows/pg18-validation.yml").read_text(), Loader=yaml.BaseLoader)
        steps = workflow["jobs"]["pg18-docker-runtime"]["steps"]
        metadata = next(s["run"] for s in steps if s.get("name") == "Validate slim seed metadata")
        for ident, digest, expected in (("123", "a" * 64, True), ("", "a" * 64, False),
                                        ("123", "", False), ("123", "z" * 64, False)):
            result = subprocess.run(["bash", "-c", metadata], env={**os.environ, "SEED_ID": ident, "SEED_SHA": digest}, capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, expected, result.stdout + result.stderr)
        body = next(s["run"] for s in steps if s.get("name") == "Verify and import slim seed for runtime test")
        body = body.replace("sudo /nix/var/nix/profiles/default/bin/nix-store", "nix-store")
        seed = self.tmp / "pg18-seed"
        seed.mkdir()
        archive = seed / "seed.nix.gz"
        archive.write_bytes(gzip.compress(b"closure"))
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        for name, script in {
            "nix": 'echo /nix/store/slim-output',
            "nix-store": 'case "$1" in --import) cat >/dev/null; [[ "$CASE" != import_fail ]] ;; --check-validity) [[ "$CASE" != wrong_output ]] ;; esac',
        }.items():
            path = self.bin / name
            path.write_text("#!/usr/bin/env bash\n" + script + "\n")
            path.chmod(0o755)
        for case, sha, expected in (("present", digest, True), ("tampered", "0" * 64, False),
                                     ("import_fail", digest, False), ("wrong_output", digest, False)):
            result = subprocess.run(["bash", "-e", "-c", body], env={**os.environ,
                "PATH": f"{self.bin}:{os.environ['PATH']}", "RUNNER_TEMP": str(self.tmp),
                "SEED_SHA": sha, "CASE": case}, capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, expected, result.stdout + result.stderr)

    def test_slim_build_exports_required_closure_and_fails_closed(self):
        for name, script in {
            "nix": 'printf "nix %s\\n" "$*" >> "$PG18_TEST_CALLS"; if [[ "$1" == eval ]]; then echo /nix/store/slim-output; elif [[ "$CASE" == build_fail ]]; then exit 42; fi',
            "nix-store": 'printf "nix-store %s\\n" "$*" >> "$PG18_TEST_CALLS"; case "$1" in --check-validity) [[ "$CASE" != absent ]] ;; --query) echo /nix/store/slim-output ;; --export) [[ "$CASE" != export_fail ]] || exit 43; printf closure ;; esac',
            "df": 'printf "Filesystem 1024-blocks Used Available Capacity Mounted\\nmock 99999999 0 90000000 0%% /\\n"',
        }.items():
            path = self.bin / name
            path.write_text("#!/usr/bin/env bash\n" + script + "\n")
            path.chmod(0o755)
        for case, expected in (("present", 0), ("absent", 1), ("export_fail", 43), ("build_fail", 42)):
            with self.subTest(case=case):
                self.calls.write_text("")
                seed = self.tmp / ("export-" + case)
                result = subprocess.run(["bash", str(ROOT / "scripts/validate-pg18.sh"), "--phase", "slim",
                    "--skip-docker-build", "--skip-docker-test", "--log-dir", str(self.tmp / ("log-" + case))],
                    cwd=ROOT, env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
                        "PG18_TEST_CALLS": str(self.calls), "PG18_DOCKER_SEED_EXPORT_DIR": str(seed), "CASE": case},
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                if expected == 0:
                    self.assertEqual(gzip.decompress((seed / "seed.nix.gz").read_bytes()), b"closure")
                    self.assertIn("nix-store --export /nix/store/slim-output", self.calls.read_text())
                else:
                    self.assertFalse((seed / "seed.nix.gz").exists())

    def test_required_seed_digest_and_build_fail_closed(self):
        seed = self.tmp / "seed"
        seed.mkdir()
        archive = seed / "seed.nix.gz"
        archive.write_bytes(gzip.compress(b"closure"))
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "PG18_TEST_CALLS": str(self.calls)}
        for label, directory, sha, fail, success in (
            ("valid", str(seed), digest, "", True),
            ("rerun", str(seed), digest, "", True),
            ("missing-dir", "", digest, "", False),
            ("missing-sha", str(seed), "", "", False),
            ("tampered", str(seed), "0" * 64, "", False),
            ("build-fails", str(seed), digest, "docker", False),
        ):
            with self.subTest(label=label):
                self.calls.write_text("")
                result = subprocess.run(["bash", str(ROOT / "scripts/validate-pg18.sh"),
                    "--skip-nix-builds", "--skip-docker-test", "--log-dir", str(self.tmp / label)],
                    cwd=ROOT, env={**env, "PG18_DOCKER_SEED_DIR": directory,
                        "PG18_DOCKER_SEED_SHA256": sha, "PG18_TEST_FAIL": fail},
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
                calls = self.calls.read_text()
                if label in ("valid", "rerun", "build-fails"):
                    self.assertIn(f"--build-context pg18seed={seed}", calls)
                    self.assertIn("--build-arg PG18_REQUIRE_SEED=1", calls)
                else:
                    self.assertNotIn("docker ", calls)
        archive.unlink()
        self.calls.write_text("")
        result = subprocess.run(["bash", str(ROOT / "scripts/validate-pg18.sh"), "--skip-nix-builds",
            "--skip-docker-test", "--log-dir", str(self.tmp / "missing-file")], cwd=ROOT,
            env={**env, "PG18_DOCKER_SEED_DIR": str(seed), "PG18_DOCKER_SEED_SHA256": digest},
            capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("docker ", self.calls.read_text())

    def test_dockerfile_seed_import_and_output_guard(self):
        dockerfile = (ROOT / "Dockerfile-18").read_text()
        body = dockerfile.split("RUN --mount=type=bind,from=pg18seed,target=/pg18seed,ro", 1)[1].split("\n\n", 1)[0].lstrip(" \\\n")
        seed = self.tmp / "dockerfile-seed"
        seed.mkdir()
        body = body.replace("/pg18seed/seed.nix.gz", str(seed / "seed.nix.gz"))
        (seed / "seed.nix.gz").write_bytes(gzip.compress(b"closure"))
        for name, script in {
            "nix": 'echo /nix/store/expected',
            "nix-store": 'case "$1" in --import) cat >/dev/null; [[ "$CASE" != import_fail ]] ;; --check-validity) [[ "$2" == /nix/store/expected && "$CASE" != wrong_output ]] ;; *) exit 90 ;; esac',
        }.items():
            path = self.bin / name
            path.write_text("#!/usr/bin/env bash\n" + script + "\n")
            path.chmod(0o755)
        for case, expected in (("present", True), ("import_fail", False), ("wrong_output", False)):
            with self.subTest(case=case):
                result = subprocess.run(["bash", "-c", body], env={**os.environ,
                    "PATH": f"{self.bin}:{os.environ['PATH']}", "PG18_REQUIRE_SEED": "1", "CASE": case},
                    capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, expected, result.stdout + result.stderr)
        (seed / "seed.nix.gz").unlink()
        for required in ("0", "1"):
            result = subprocess.run(["bash", "-c", body], env={**os.environ,
                "PATH": f"{self.bin}:{os.environ['PATH']}", "PG18_REQUIRE_SEED": required, "CASE": "present"},
                capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, required == "0", result.stdout + result.stderr)

    def test_docker_test_dispatches_pg18_app_and_propagates_failure(self):
        for fail, expected in (("", 0), ("docker-image-test-pg18", 42)):
            with self.subTest(fail=fail):
                self.calls.write_text("")
                log_dir = self.tmp / ("harness-fail" if fail else "harness-success")
                env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
                       "PG18_TEST_CALLS": str(self.calls), "PG18_TEST_FAIL": fail}
                result = subprocess.run(
                    ["bash", str(ROOT / "scripts/validate-pg18.sh"), "--skip-nix-builds",
                     "--skip-docker-build", "--log-dir", str(log_dir)],
                    cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                self.assertEqual(self.calls.read_text().splitlines(), [
                    "nix run .#docker-image-test-pg18 -- --no-build --image-tag "
                    "pg-docker-test:18 Dockerfile-18"])
                self.assertTrue((log_dir / "15-docker-image-test.log").exists())
                summary = (log_dir / "summary.txt").read_text()
                if fail:
                    self.assertIn("exit_code=42", summary)
                    self.assertNotIn("finished successfully", summary)
                else:
                    self.assertIn("finished successfully", summary)

    def test_docker_test_packages_keep_pg18_isolated_and_legacy_compatible(self):
        apps = (ROOT / "nix/apps.nix").read_text()
        packages = (ROOT / "nix/packages/default.nix").read_text()
        self.assertIn('docker-image-test = mkApp "docker-image-test";', apps)
        self.assertIn('docker-image-test-pg18 = mkApp "docker-image-test-pg18";', apps)
        def package_block(name):
            return packages.split(f"{name} = pkgs.callPackage ./docker-image-test.nix {{", 1)[1].split("};", 1)[0]
        dedicated = package_block("docker-image-test-pg18")
        self.assertIn('dedicatedPg18 = true;', dedicated)
        self.assertIn('psql_18 = self\'.packages."psql_18_slim/bin";', dedicated)
        self.assertIn('pg_regress = pkgs.callPackage ../ext/pg_regress.nix {', dedicated)
        self.assertIn('postgresql = pkgs.postgresql_18.override { systemdSupport = false;', dedicated)
        for legacy in ("psql_15", "psql_17", "psql_orioledb-17"):
            self.assertNotIn(legacy, dedicated)
            self.assertIn(legacy, package_block("docker-image-test"))
        self.assertIn("inherit (self'.packages) pg_regress;", package_block("docker-image-test"))
        self.assertIn('postgresqlPackage = self\'.packages."postgresql_${version}";', packages)

    def test_dedicated_harness_rejects_other_versions_before_effects(self):
        # Render the small set of Nix conditional fragments directly, so this
        # behavioral guard runs even on machines without Nix installed.
        source = (ROOT / "nix/packages/docker-image-test.nix").read_text()
        body = textwrap.dedent(source.split("  text = ''\n", 1)[1].rsplit("\n  '';", 1)[0])
        body = re.sub(r"\$\{if dedicatedPg18 then ''(.*?)'' else ''(.*?)''\}",
                      lambda m: m.group(1), body, flags=re.S)
        pattern = r"\$\{lib\.optionalString (\(!dedicatedPg18\)|dedicatedPg18) ''(.*?)''\}"
        body = re.sub(pattern, lambda m: m.group(2) if m.group(1) == "dedicatedPg18" else "", body, flags=re.S)
        self.assertNotIn("${lib.optionalString", body)
        body = body.replace("''${", "${")
        body = body.replace("${psql_18}", "/pg18").replace("${pg_regress}", "/regress18")
        self.assertNotIn("${psql_15}", body)
        self.assertNotIn("${psql_17}", body)
        self.assertNotIn("${psql_orioledb-17}", body)
        self.assertIn('regress_bindir+=(--bindir="/pg18/bin")', body)
        self.assertIn('"${regress_bindir[@]}"', body)
        docker = self.bin / "docker"
        docker.write_text("#!/usr/bin/env bash\nprintf '%s\\n' \"$*\" >> \"$PG18_TEST_CALLS\"\n[[ $1 != run ]] || exit 42\n")
        docker.chmod(0o755)
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "PG18_TEST_CALLS": str(self.calls), "TMPDIR": str(self.tmp)}
        for args in (["Dockerfile-15"], ["Dockerfile-17"], ["Dockerfile-orioledb-17"],
                     ["--target", "variant-17", "Dockerfile-18"],
                     ["--target", "", "Dockerfile-18"],
                     ["--target", "variant-17", "--target", "", "Dockerfile-18"],
                     ["Dockerfile-18", "Dockerfile-17"]):
            with self.subTest(args=args):
                self.calls.write_text("")
                result = subprocess.run(["bash", "-c", body, "harness", *args], cwd=ROOT,
                                        env=env, capture_output=True, text=True, timeout=30)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.calls.read_text(), "")
        result = subprocess.run(["bash", "-c", body, "harness", "--help"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("docker-image-test-pg18", result.stdout)
        self.assertIn("Dockerfile-18", result.stdout)
        self.assertNotIn("--target", result.stdout)
        self.assertNotIn("Dockerfile-17", result.stdout)
        self.calls.write_text("")
        result = subprocess.run(["bash", "-c", body, "harness", "--no-build", "Dockerfile-18"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 42, result.stdout + result.stderr)
        self.assertIn("/pg18/bin/psql", result.stdout)
        self.assertIn("/pg18/bin/pg_isready", result.stdout)
        self.assertIn("/regress18/bin/pg_regress", result.stdout)
        self.assertIn("image inspect", self.calls.read_text())

    def test_legacy_upgrades_are_explicit_and_failure_is_fatal(self):
        result, calls, _ = self.run_phase("checks-legacy-upgrades")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(calls, ["nix build .#checks.x86_64-linux.ext-pgmq -L",
                                 "nix build .#checks.x86_64-linux.ext-postgis -L"])
        result, calls, _ = self.run_phase("checks-legacy-upgrades", "ext-pgmq")
        self.assertEqual(result.returncode, 42)
        self.assertEqual(len(calls), 1)

    def test_smoke_cluster_cleanup_on_success_and_failures(self):
        nix = (ROOT / "nix/checks.nix").read_text()
        body = nix.split('pg18ExtensionSmoke = name: sql:', 1)[1].split("''", 2)[1]
        body = textwrap.dedent(body).replace('${self\'.packages."psql_18/bin"}', str(self.tmp))
        body = body.replace('${sql}', "SELECT 1;")
        calls_file = self.tmp / "smoke-calls"
        for name, script in {
            "initdb": 'printf "initdb %s\\n" "$*" >> "$SMOKE_CALLS"',
            "pg_ctl": 'printf "pg_ctl %s\\n" "$*" >> "$SMOKE_CALLS"',
            "psql": 'if [[ "$*" == *server_version_num* ]]; then echo "$SMOKE_VERSION"; else cat >/dev/null; exit "$SMOKE_SQL_STATUS"; fi',
        }.items():
            path = self.bin / name
            path.write_text("#!/usr/bin/env bash\n" + script + "\n")
            path.chmod(0o755)
        env = os.environ.copy()
        env.update(SMOKE_CALLS=str(calls_file), out=str(self.tmp / "output"))
        for version, sql_status, expected in (("180001", "0", 0), ("170001", "0", 1),
                                               ("190000", "0", 1), ("180001", "7", 7)):
            with self.subTest(version=version, sql_status=sql_status):
                calls_file.write_text("")
                Path(env["out"]).unlink(missing_ok=True)
                env.update(SMOKE_VERSION=version, SMOKE_SQL_STATUS=sql_status)
                result = subprocess.run(["bash", "-c", body], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                calls = calls_file.read_text().splitlines()
                self.assertTrue(any(" -m immediate -w stop" in call for call in calls), calls)
                data_dir = next(call.split(" -D ", 1)[1].split()[0] for call in calls if call.startswith("initdb "))
                self.assertFalse(Path(data_dir).parent.exists())
                self.assertEqual(Path(env["out"]).exists(), expected == 0)

    def test_pg18_smoke_and_harness_target_selected_package(self):
        nix = (ROOT / "nix/checks.nix").read_text()
        self.assertIn('lib.optionalAttrs (majorVersion == "18")', nix)
        for key in ("PSQL15_BINDIR", "PSQL17_BINDIR", "PSQL18_BINDIR", "PSQLORIOLEDB17_BINDIR"):
            self.assertIn(key + ' = "${pgpkg}";', nix)
        self.assertEqual(nix.count("postgresql = self'.packages.postgresql_18;"), 2)
        for required in ("ext-pg18-pgmq =", "ext-pg18-postgis =", "--auth=trust -U postgres",
                         "listen_addresses=", "trap cleanup EXIT", "server_version_num",
                         "CREATE EXTENSION pgmq", "pgmq.send(", "pgmq.read(", "pgmq.archive(",
                         "pgmq.a_ci_smoke", "CREATE EXTENSION postgis", "ST_SRID(geom)", "ST_AsText(geom)"):
            self.assertIn(required, nix)

    def test_output_plugin_allowlist_is_pg18_scoped(self):
        expected = "output_plugin_libraries = 'pgoutput, test_decoding, wal2json'"
        server = (ROOT / "nix/tools/run-server.sh.in").read_text()
        match = re.search(r'(?ms)^if \[\[ "\$VERSION" == "18" \]\]; then\n(.*?)^fi$', server)
        self.assertIsNotNone(match)
        self.assertEqual(server.count("output_plugin_libraries"), 1)
        for version in ("18", "17", "15", "orioledb-17"):
            with self.subTest(version=version):
                config = self.tmp / ("server-" + version) / "postgresql.conf"
                config.parent.mkdir()
                config.write_text("")
                result = subprocess.run(["bash", "-c", match.group(0)],
                                        env={**os.environ, "VERSION": version,
                                             "DATDIR": str(config.parent)},
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(config.read_text(), expected + "\n" if version == "18" else "")
        nix = (ROOT / "nix/checks.nix").read_text()
        pg18 = re.search(r"(?s)\$\{lib\.optionalString \(majorVersion == \"18\"\) ''(.*?)''\}", nix[nix.index('substitute ${./tests/postgresql.conf.in}'):])
        self.assertIsNotNone(pg18)
        self.assertIn('echo "' + expected + '"', pg18.group(1))
        config_script = nix.split('                {\n', 1)[1].split('                } >> "$PGTAP_CLUSTER"/postgresql.conf', 1)[0]
        config_script = '{\n' + config_script + '\n} >> "$PGTAP_CLUSTER"/postgresql.conf'
        for version in ("18", "17", "15", "orioledb-17"):
            with self.subTest(harness_version=version):
                rendered = config_script.replace(pg18.group(0), pg18.group(1) if version == "18" else "")
                rendered = rendered.replace('${pgPort}', '5432')
                cluster = self.tmp / ("harness-" + version)
                cluster.mkdir()
                result = subprocess.run(["bash", "-c", rendered], capture_output=True, text=True,
                                        env={**os.environ, "PGTAP_CLUSTER": str(cluster)})
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = ([expected] if version == "18" else []) + ["listen_addresses = '127.0.0.1'", "port = 5432"]
                self.assertEqual((cluster / "postgresql.conf").read_text().splitlines(), lines)
                self.assert_shellcheck(rendered)
        self.assertEqual(nix.count("output_plugin_libraries"), 1)
        dockerfile = (ROOT / "Dockerfile-18").read_text()
        self.assertIn('echo "' + expected + '"', dockerfile)
        self.assertEqual(dockerfile.count("output_plugin_libraries"), 1)

    def assert_shellcheck(self, script):
        shellcheck = shutil.which("shellcheck")
        if shellcheck:
            result = subprocess.run([shellcheck, "-s", "bash", "-"], input=script,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_pg18_wal2json_pgtap_failure_is_fatal_and_scoped(self):
        nix = (ROOT / "nix/checks.nix").read_text()
        loop = nix.split('for t in $(printf "%s\\n"', 1)[1].split('\n                done', 1)[0]
        body = loop[loop.index('if ${lib.boolToString'):]
        for version, test, status, expected, route in (
            ("18", "wal2json", "0", 0, "direct"),
            ("18", "wal2json", "3", 1, "direct"),
            ("17", "wal2json", "3", 0, "legacy"),
            ("15", "wal2json", "3", 0, "legacy"),
            ("orioledb-17", "wal2json", "3", 0, "legacy"),
            ("18", "other", "3", 0, "legacy"),
        ):
            with self.subTest(version=version, test=test, status=status):
                script = body.replace('${lib.boolToString (majorVersion == "18")}',
                                      'true' if version == "18" else 'false')
                script = script.replace('${pgPort}', '5432').replace('${./tests/sql}', '/tests/sql')
                script = ('t=$TEST_NAME\npsql() { echo direct; return "$STATUS"; }\n'
                          'log_cmd() { echo legacy; return 0; }\n'
                          'log() { :; }\n' + script)
                self.assert_shellcheck(script)
                result = subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                                        env={**os.environ, "TEST_NAME": test, "STATUS": status})
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertEqual(result.stdout.strip(), route)

    def test_wal2json_smoke_uses_committed_message_and_stdin(self):
        smoke = (ROOT / "scripts/smoke-pg18-full-parity.sh").read_text()
        probe = smoke.split('echo "-- logical decoding with wal2json --"', 1)[1].split(
            'echo "-- create extension smoke --"', 1)[0]
        self.assertIn("SET synchronous_commit = on;", probe)
        self.assertIn("pg_logical_emit_message(true, 'qa_wal2json', 'decoding_probe')", probe)
        self.assertEqual(probe.count('docker exec -i "$NAME" psql'), 2)
        self.assertIn("pg_create_logical_replication_slot(:'slot', 'wal2json', true)", probe)
        self.assertIn("pg_drop_replication_slot(:'slot')", probe)
        self.assertIn("WHERE slot_name = :'slot'", probe)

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
