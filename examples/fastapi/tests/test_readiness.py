"""Offline tests: plans and synthetic observations, without services."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

FASTAPI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASTAPI))
from readiness.lab import (MILESTONES, PROFILES, agent_durations, canonical_bytes,
                           compare_budget, compare_observations, make_plan, plan_sha256, validate_plan)


class PlanTests(unittest.TestCase):
    def test_repeatable_across_processes_and_changes_with_seed(self):
        plan = make_plan("small", 42)
        self.assertEqual(canonical_bytes(plan), canonical_bytes(make_plan("small", 42)))
        self.assertNotEqual(plan_sha256(plan), plan_sha256(make_plan("small", 43)))
        result = subprocess.run([sys.executable, "-m", "readiness.lab", "--profile", "small", "--seed", "42"],
                                cwd=FASTAPI, check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), plan)
        self.assertEqual(plan_sha256(plan), "f49b77c1cb0981fbc1dc0f13ce6e180d988558815a90efdcd3b0b8c6e004ae8f")

    def test_profiles_have_valid_relationships_and_schedule(self):
        for profile, settings in PROFILES.items():
            with self.subTest(profile=profile):
                plan = make_plan(profile, 123)
                self.assertEqual(len(plan["items"]), settings["items"])
                self.assertEqual(len(plan["operations"]), settings["requests"])
                self.assertEqual(plan["budget_status"], "proposed")
                ids = {item["id"] for item in plan["items"]}
                operations = plan["operations"]
                self.assertEqual(len(ids), settings["items"])
                self.assertEqual(len({op["id"] for op in operations}), len(operations))
                self.assertTrue(all(op["item_id"] in ids for op in operations))
                self.assertEqual({op["scenario"] for op in operations}, {"read", "write", "enqueue"})
                offsets = [op["offset_ms"] for op in operations]
                self.assertEqual(offsets, sorted(offsets))
                self.assertGreaterEqual(offsets[0], 0)
                self.assertLess(offsets[-1], settings["seconds"] * 1000)

    def test_rejects_invalid_inputs(self):
        for profile, seed in (("large", 1), ("small", -1), ("small", 2**32), ("small", True), ("small", 1.5)):
            with self.subTest(profile=profile, seed=seed), self.assertRaises(ValueError):
                make_plan(profile, seed)


class ObservationTests(unittest.TestCase):
    def test_each_agent_records_time_from_one_start(self):
        events = {"mock": "2026-01-01T00:00:05Z", "sdk": "2026-01-01T00:00:30+00:00",
                  "environment": "2026-01-01T00:02:00Z"}
        result = agent_durations("agent-a", "2026-01-01T00:00:00Z", events)
        self.assertEqual(result["status"], "recorded")
        self.assertEqual(result["seconds_to_first"], dict(zip(MILESTONES, (5, 30, 120))))
        incomplete = agent_durations("agent-b", "2026-01-01T00:00:00Z", {"mock": events["mock"]})
        self.assertEqual(incomplete["status"], "incomplete")
        self.assertIsNone(incomplete["seconds_to_first"]["sdk"])

    def test_invalid_observations_are_rejected(self):
        for agent, start, milestones in (("", "2026-01-01T00:00:00Z", {}),
               ("a", "2026-01-01T00:00:00", {}),
               ("a", "2026-01-01T00:00:00Z", {"mock": "2025-12-31T23:59:59Z"}),
               ("a", "2026-01-01T00:00:00Z", {"other": "2026-01-01T00:00:01Z"})):
            with self.subTest(agent=agent, start=start, milestones=milestones), self.assertRaises(ValueError):
                agent_durations(agent, start, milestones)

    def test_missing_excess_and_bad_values_block_with_owner(self):
        for profile, config in PROFILES.items():
            valid = {name: limit for name, (_, limit) in config["budget"].items()}
            result = compare_budget(profile, valid, "ops")
            self.assertEqual(result["status"], "within_proposed_budget")
            self.assertEqual(result["release_decision"], "not_evaluated")
            for name, (direction, limit) in config["budget"].items():
                with self.subTest(profile=profile, metric=name):
                    for value in (None, float("nan"), True, -1, limit + 1 if direction == "max" else limit - 1):
                        data = {**valid, name: value}
                        result = compare_budget(profile, data, "ops")
                        self.assertEqual(result["status"], "blocked")
                        self.assertTrue(any(issue["metric"] == name and issue["owner"] == "ops" for issue in result["issues"]))
            missing = valid.copy()
            del missing["p99_ms"]
            self.assertEqual(compare_budget(profile, missing, "ops")["issues"][0]["metric"], "p99_ms")
        huge = {name: limit for name, (_, limit) in PROFILES["small"]["budget"].items()}
        huge["ram_peak_mib"] = 10**1000
        self.assertEqual(compare_budget("small", huge, "ops")["status"], "blocked")
        huge["ram_peak_mib"] = 1024
        huge.update(p50_ms=90, p95_ms=80, p99_ms=70)
        result = compare_budget("small", huge, "ops")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual({issue["metric"] for issue in result["issues"]}, {"p95_ms", "p99_ms"})
        with self.assertRaises(ValueError):
            compare_budget("small", {}, "")
        with self.assertRaises(ValueError):
            compare_budget("small", {"typo": 1}, "ops")


class IntegratedOfflineTests(unittest.TestCase):
    def test_plan_validation_rejects_tampering_even_if_hash_is_recomputed(self):
        for profile in PROFILES:
            plan = make_plan(profile, 42)
            self.assertEqual(validate_plan(plan), plan_sha256(plan))
            mutations = (lambda p: p["operations"][0].update(offset_ms=1),
                         lambda p: p["items"][0].update(id="unexpected"),
                         lambda p: p["budget"]["p50_ms"].update(limit=0),
                         lambda p: p.update(concurrency=True),
                         lambda p: p.update(extra="field"))
            for mutate in mutations:
                with self.subTest(profile=profile, mutation=mutate):
                    changed = json.loads(canonical_bytes(plan))
                    mutate(changed)
                    self.assertNotEqual(plan_sha256(changed), plan_sha256(plan))
                    with self.assertRaises(ValueError):
                        validate_plan(changed)
        for invalid in (None, {}, {"profile": [], "seed": 1}):
            with self.assertRaises(ValueError):
                validate_plan(invalid)

    def test_invalid_measurements_are_json_safe_and_blocked(self):
        plan = make_plan("small", 42)
        valid = {name: limit for name, (_, limit) in PROFILES["small"]["budget"].items()}
        for invalid in (float("nan"), float("inf"), -1, True, object()):
            with self.subTest(invalid=repr(invalid)):
                report = compare_observations(plan, {**valid, "p50_ms": invalid}, [], "ops")
                self.assertIsNone(report["measurements"]["p50_ms"])
                self.assertEqual(report["status"], "blocked")
                self.assertTrue(any(i["metric"] == "p50_ms" and i["owner"] == "ops"
                                    for i in report["issues"]))
                json.dumps(report, allow_nan=False)

    def test_comparison_preserves_profile_agent_values_and_gaps(self):
        events = {"mock": "2026-01-01T00:00:05Z", "sdk": "2026-01-01T00:00:30Z",
                  "environment": "2026-01-01T00:02:00Z"}
        agents = [{"agent": "b", "started": "2026-01-01T00:00:00Z", "milestones": events},
                  {"agent": "a", "started": "2026-01-01T00:00:00Z",
                   "milestones": {**events, "mock": "2026-01-01T00:00:10Z"}}]
        for profile, config in PROFILES.items():
            plan = make_plan(profile, 7)
            measures = {name: limit for name, (_, limit) in config["budget"].items()}
            report = compare_observations(plan, measures, agents, "ops")
            self.assertEqual(report["status"], "recorded_offline")
            self.assertEqual(report["release_decision"], "not_evaluated")
            self.assertEqual(report["measurements"], measures)
            self.assertEqual(report["profile"], profile)
            self.assertEqual(report["agent_comparison"]["mock"],
                             {"seconds_by_agent": {"a": 10, "b": 5}, "spread_seconds": 5})
            missing = [dict(agents[0], milestones={"mock": events["mock"]})]
            report = compare_observations(plan, {}, missing, "ops")
            self.assertEqual(report["status"], "blocked")
            self.assertTrue(any(i.get("agent") == "b" and i["metric"] == "seconds_to_first.sdk"
                                and i["owner"] == "ops" for i in report["issues"]))
            self.assertIsNone(report["agent_comparison"]["mock"]["spread_seconds"])
            self.assertEqual(compare_observations(plan, measures, [], "ops")["status"], "blocked")
            with self.assertRaises(ValueError):
                compare_observations(plan, measures, [agents[0], agents[0]], "ops")
            with self.assertRaises(ValueError):
                compare_observations(plan, measures, [{"agent": "a"}], "ops")


if __name__ == "__main__":
    unittest.main()
