"""Reproducible synthetic workload plans; no network or service execution."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime
from uuid import UUID, uuid5

NAMESPACE = UUID("94a33ed8-9f62-5c54-a04c-8c89136d48bd")
# Illustrative preparation budgets, not operational approvals or measurements.
PROFILES = {
    "small": {"items": 100, "requests": 300, "seconds": 60, "concurrency": 4,
              "budget": {"p50_ms": ("max", 100), "p95_ms": ("max", 300), "p99_ms": ("max", 600),
                         "throughput_per_s": ("min", 5), "ram_peak_mib": ("max", 1024),
                         "wal_mib": ("max", 256), "lock_wait_ms": ("max", 1000),
                         "autovacuum_lag_s": ("max", 300), "pool_in_use": ("max", 8),
                         "queue_delay_s": ("max", 30)}},
    "medium": {"items": 1000, "requests": 3000, "seconds": 300, "concurrency": 12,
               "budget": {"p50_ms": ("max", 150), "p95_ms": ("max", 400), "p99_ms": ("max", 800),
                          "throughput_per_s": ("min", 10), "ram_peak_mib": ("max", 2048),
                          "wal_mib": ("max", 1024), "lock_wait_ms": ("max", 2000),
                          "autovacuum_lag_s": ("max", 600), "pool_in_use": ("max", 24),
                          "queue_delay_s": ("max", 60)}},
}
SCENARIOS = ("read", "write", "enqueue")
MILESTONES = ("mock", "sdk", "environment")


def _id(seed: int, kind: str, index: int) -> str:
    return str(uuid5(NAMESPACE, f"{seed}:{kind}:{index}"))


def make_plan(profile: str, seed: int) -> dict:
    """Return an immutable-by-convention plan; same inputs produce identical JSON."""
    if profile not in PROFILES:
        raise ValueError("unknown profile")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be an unsigned 32-bit integer")
    settings = PROFILES[profile]
    items = [{"id": _id(seed, "item", index), "workspace": f"workspace-{index % 2}",
              "name": f"synthetic-{index:06d}"} for index in range(settings["items"])]
    operations = []
    for index in range(settings["requests"]):
        scenario = SCENARIOS[index % len(SCENARIOS)]
        operations.append({"id": _id(seed, f"{profile}-operation", index),
                           "scenario": scenario, "item_id": items[int.from_bytes(hashlib.sha256(f"{seed}:item-selection:{index}".encode("ascii")).digest(), "big") % len(items)]["id"],
                           "offset_ms": index * settings["seconds"] * 1000 // settings["requests"]})
    return {"schema": 1, "profile": profile, "seed": seed,
            "window_seconds": settings["seconds"], "concurrency": settings["concurrency"],
            "budget_status": "proposed", "budget": {name: {"direction": direction, "limit": limit}
                           for name, (direction, limit) in settings["budget"].items()},
            "items": items, "operations": operations}


def canonical_bytes(plan: dict) -> bytes:
    return json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def plan_sha256(plan: dict) -> str:
    return hashlib.sha256(canonical_bytes(plan)).hexdigest()


def validate_plan(plan: dict) -> str:
    """Verify every field against the plan regenerated from its profile and seed.

    A self-consistent digest alone cannot prove that a plan follows the schedule
    or budget. Return the digest only after checking the complete canonical form.
    """
    if not isinstance(plan, dict):
        raise ValueError("plan must be a mapping")
    profile, seed = plan.get("profile"), plan.get("seed")
    if not isinstance(profile, str):
        raise ValueError("unknown profile")
    expected = make_plan(profile, seed)
    # Canonical JSON also distinguishes booleans, floats and integers, unlike ==.
    try:
        actual = canonical_bytes(plan)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("plan is not canonical JSON") from exc
    if actual != canonical_bytes(expected):
        raise ValueError("plan differs from deterministic reference")
    return hashlib.sha256(actual).hexdigest()


def _timestamp(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError("timestamps must be ISO 8601 with timezone") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("timestamps must be ISO 8601 with timezone")
    return result


def agent_durations(agent: str, started: str, milestones: dict[str, str]) -> dict:
    """Calculate elapsed seconds from the same start; preserve missing milestones."""
    if not isinstance(agent, str) or not agent.strip():
        raise ValueError("synthetic agent identifier required")
    if not isinstance(milestones, dict) or set(milestones) - set(MILESTONES):
        raise ValueError("unknown milestone")
    start = _timestamp(started)
    elapsed = {}
    for name in MILESTONES:
        if name not in milestones:
            elapsed[name] = None
            continue
        seconds = (_timestamp(milestones[name]) - start).total_seconds()
        if seconds < 0:
            raise ValueError(f"{name} precedes start")
        elapsed[name] = seconds
    return {"agent": agent, "started": started, "seconds_to_first": elapsed,
            "status": "incomplete" if None in elapsed.values() else "recorded"}


def _valid_measurement(value: object) -> bool:
    # Integers can exceed float range; they are finite without conversion.
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and (isinstance(value, int) or math.isfinite(value)) and value >= 0)


def compare_budget(profile: str, measurements: dict, owner: str) -> dict:
    """Evaluate synthetic measurements only. This is not release acceptance."""
    if profile not in PROFILES:
        raise ValueError("unknown profile")
    if not isinstance(owner, str) or not owner.strip():
        raise ValueError("owner required")
    if not isinstance(measurements, dict):
        raise ValueError("measurements must be a mapping")
    budget = PROFILES[profile]["budget"]
    unexpected = set(measurements) - set(budget)
    if unexpected:
        raise ValueError(f"unknown metrics: {sorted(unexpected)}")
    issues = []
    for metric, (direction, limit) in budget.items():
        value = measurements.get(metric)
        if not _valid_measurement(value):
            issues.append({"metric": metric, "reason": "missing or invalid", "owner": owner})
        elif (direction == "max" and value > limit) or (direction == "min" and value < limit):
            issues.append({"metric": metric, "reason": f"violates {direction} {limit}", "owner": owner})
    for low, high in (("p50_ms", "p95_ms"), ("p95_ms", "p99_ms")):
        left, right = measurements.get(low), measurements.get(high)
        if _valid_measurement(left) and _valid_measurement(right) and left > right:
            issues.append({"metric": high, "reason": f"{low} exceeds {high}", "owner": owner})
    return {"profile": profile, "status": "blocked" if issues else "within_proposed_budget",
            "issues": issues, "release_decision": "not_evaluated"}


def compare_observations(plan: dict, measurements: dict, agents: list[dict], owner: str) -> dict:
    """Compare offline observations against a validated plan, retaining gaps.

    Agent observations are raw timestamps with keys agent, started and milestones.
    They are descriptive: no agent-duration target has been approved here.
    """
    digest = validate_plan(plan)
    performance = compare_budget(plan["profile"], measurements, owner)
    if not isinstance(agents, list):
        raise ValueError("agents must be a list")
    results, seen = [], set()
    issues = list(performance["issues"])
    for observation in agents:
        if not isinstance(observation, dict) or set(observation) != {"agent", "started", "milestones"}:
            raise ValueError("agent observation requires agent, started and milestones")
        result = agent_durations(observation["agent"], observation["started"], observation["milestones"])
        agent = result["agent"].strip()
        if agent in seen:
            raise ValueError("duplicate agent")
        seen.add(agent)
        result["agent"] = agent
        results.append(result)
        for milestone, seconds in result["seconds_to_first"].items():
            if seconds is None:
                issues.append({"metric": f"seconds_to_first.{milestone}", "agent": agent,
                               "reason": "missing milestone", "owner": owner})
    if not results:
        issues.append({"metric": "agents", "reason": "no agent observations", "owner": owner})
    results.sort(key=lambda result: result["agent"])
    comparison = {}
    for milestone in MILESTONES:
        values = {result["agent"]: result["seconds_to_first"][milestone] for result in results}
        available = [value for value in values.values() if value is not None]
        comparison[milestone] = {"seconds_by_agent": values,
                                 "spread_seconds": max(available) - min(available)
                                 if len(available) >= 2 else None}
    return {"profile": plan["profile"], "plan_sha256": digest,
            "measurements": {name: value if _valid_measurement(value) else None
                             for name, value in measurements.items()}, "performance": performance,
            "agents": results, "agent_comparison": comparison, "issues": issues,
            "status": "blocked" if issues else "recorded_offline",
            "release_decision": "not_evaluated"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES), required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    plan = make_plan(args.profile, args.seed)
    print(canonical_bytes(plan).decode("ascii"))


if __name__ == "__main__":
    main()
