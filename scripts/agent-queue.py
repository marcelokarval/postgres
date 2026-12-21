#!/usr/bin/env python3
"""Operational planning overlay; progress/evidence remains the sole acceptance authority."""
import argparse
import fcntl
import importlib.util
import json
import os
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_progress", REPO / "scripts/check-progress.py")
progress = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(progress)
FRONTS = {
    "add-platform-baseline": "infra",
    "make-ddl-installs-atomic": "ddl",
    "enforce-domain-invariants": "ddl",
    "harden-pg18-distribution": "infra",
    "add-pglite-agent-labs": "events-lab",
    "add-fastapi-contracts": "api",
    "deliver-durable-events": "events-lab",
    "verify-platform-readiness": "infra",
}
STATES = {"reserved", "prepared", "awaiting_review", "awaiting_runtime"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def manifest(tasks, contracts, records=None):
    records = records or {}
    check(contracts.get("version") == 1 and isinstance(contracts.get("contracts"), dict), "invalid contract manifest")
    overrides = contracts["contracts"]
    check(overrides.keys() <= tasks.keys(), "unknown contract task")
    result = {}
    for key, task in tasks.items():
        acceptance = list(task["requires"])
        override = overrides.get(key)
        # Rule scenarios, T2 and milestone evidence are never implementation shortcuts.
        title = re.sub(r"(?i)^Wave\s+\S+:\s*", "", task["title"])
        proof = (task["cases"] != [key] or task["spec"] == "closure"
                 or any(level != "T0" for level in task["levels"])
                 or bool(re.match(r"(?i)^(testar|validar|executar|ensaiar|provar|verificar|homologar|registrar)\b", title)))
        if override:
            check(set(override) == {"implementation_requires", "contract"}, "invalid contract fields")
            deps = override["implementation_requires"]
            check(isinstance(deps, list) and deps and len(deps) == len(set(deps)), "invalid contract prerequisites")
            check(set(deps) <= tasks.keys() and key not in deps, "unknown contract prerequisite")
            check(isinstance(override["contract"], str) and override["contract"].strip(), "empty contract")
            check(not proof and task["phase"] in {"1", "2B", "3", "5"}, "proof or phase cannot be anticipated")
        else:
            deps = acceptance
        ready = all(tasks[d]["state"] == "DONE" for d in deps)
        open_task = task["state"] in {"READY", "TODO"}
        result[key] = {"title": task["title"], "phase": task["phase"], "front": FRONTS[key.split('/')[0]],
                       "kind": "proof" if proof else "implementation", "state": task["state"],
                       "fingerprint": task["fingerprint"], "implementation_requires": deps,
                       "acceptance_requires": acceptance, "contract": override["contract"] if override else None,
                       "eligible": open_task and ready, "implementation_ready": ready,
                       "progress_owner": records.get(key, {}).get("owner"), "acceptance_ready": all(tasks[d]["state"] == "DONE" for d in acceptance),
                       "early_preparation": bool(override) and ready and not all(tasks[d]["state"] == "DONE" for d in acceptance)}
    return result


def path_clean(value):
    check(isinstance(value, str) and value and '\\' not in value, "invalid path")
    p = PurePosixPath(value)
    check(bool(p.parts) and not p.is_absolute() and all(part not in ("..", ".") for part in p.parts) and str(p) == value, "invalid path")
    return value


def conflicts(a, b):
    return a == b or a.startswith(b + '/') or b.startswith(a + '/')


def stale_reason(key, rec, tasks):
    if key not in tasks:
        return "task absent from current plan"
    if rec.get("fingerprint") != tasks[key]["fingerprint"]:
        return "fingerprint changed"
    if rec.get("contract_fingerprint") != contract_fingerprint(tasks[key]):
        return "implementation contract changed"
    task = tasks[key]
    if not task["implementation_ready"]:
        return "implementation prerequisites no longer satisfied"
    if task["state"] in {"IN_PROGRESS", "IMPLEMENTED", "VERIFIED"}:
        if task["progress_owner"] != rec["owner"]:
            return "progress owner changed"
    elif not task["eligible"]:
        return "task no longer eligible"
    return None


def contract_fingerprint(task):
    return progress.digest({k: task[k] for k in ("implementation_requires", "acceptance_requires", "contract", "kind")})


def validate_state(state, tasks):
    check(isinstance(state, dict) and set(state) == {"version", "reservations"} and state["version"] == 1 and isinstance(state["reservations"], dict), "invalid queue state")
    records = state["reservations"]
    check(sum(rec.get("status") in {"reserved", "prepared"} for rec in records.values() if isinstance(rec, dict)) <= 4, "more than four active fronts")
    seen = []
    fronts = set()
    for key, rec in records.items():
        check(isinstance(key, str) and isinstance(rec, dict), "invalid reservation")
        check(isinstance(rec.get("fingerprint"), str) and isinstance(rec.get("contract_fingerprint"), str), "missing reservation fingerprint")
        check(rec.get("status") in STATES, "invalid reservation state")
        check(all(isinstance(rec.get(f), str) and rec[f].strip() for f in ("owner", "worktree")), "invalid reservation identity")
        paths = rec.get("paths")
        check(isinstance(paths, list) and paths and len(paths) == len(set(paths)), "invalid reserved paths")
        for path in paths:
            path_clean(path)
            check(not any(conflicts(path, old) for old in seen), "conflicting reserved paths")
            seen.append(path)
        front = rec.get("front")
        check(front in FRONTS.values() and (key not in tasks or front == tasks[key]["front"]), "invalid reservation front")
        if rec["status"] in {"reserved", "prepared"}:
            check(front not in fronts, "front already reserved")
            fronts.add(front)
        if rec["status"] == "awaiting_review":
            reviewers = rec.get("reviewers")
            check(isinstance(reviewers, list) and len(reviewers) == 2 and all(isinstance(x, str) and x.strip() for x in reviewers), "two reviewers required")
            check(len({rec["owner"].strip().casefold(), *(x.strip().casefold() for x in reviewers)}) == 3, "reviewers must be independent")
        if rec["status"] == "awaiting_runtime":
            check(isinstance(rec.get("reason"), str) and rec["reason"].strip(), "runtime reason required")


def mutate(state, tasks, args):
    records = state["reservations"]
    if args.command == "reserve":
        check(args.task in tasks, "unknown task")
        task = tasks[args.task]
        check(task["eligible"], "task is not eligible for implementation")
        check(args.task not in records, "task already reserved")
        check(args.owner.strip() and args.worktree.strip(), "owner and worktree required")
        records[args.task] = {"status": "reserved", "owner": args.owner, "worktree": args.worktree,
                              "paths": args.path, "front": task["front"], "fingerprint": task["fingerprint"],
                              "contract_fingerprint": contract_fingerprint(task)}
    else:
        check(args.task in records, "reservation missing")
        rec = records[args.task]
        check((rec["owner"], rec["worktree"]) == (args.owner, args.worktree), "reservation owner/worktree mismatch")
        if args.command == "release":
            del records[args.task]
            return
        check(not stale_reason(args.task, rec, tasks), "stale reservation: " + str(stale_reason(args.task, rec, tasks)))
        if args.command == "prepare":
            check(rec["status"] in {"reserved", "awaiting_runtime"}, "invalid transition")
            rec["status"] = "prepared"
            rec.pop("reason", None)
        elif args.command == "review":
            check(rec["status"] == "prepared", "prepare before review")
            rec.update(status="awaiting_review", reviewers=[args.technical, args.semantic])
        elif args.command == "wait-runtime":
            check(rec["status"] in {"prepared", "awaiting_review"}, "prepare before waiting for runtime")
            rec.update(status="awaiting_runtime", reason=args.reason)
            rec.pop("reviewers", None)
    validate_state(state, tasks)


def add_availability(tasks, state):
    for key, task in tasks.items():
        task["available"] = task["eligible"] and key not in state["reservations"] and not any(
            rec["front"] == task["front"] and rec["status"] in {"reserved", "prepared"}
            for rec in state["reservations"].values())


def default_state():
    proc = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=REPO, check=True, capture_output=True, text=True)
    common = Path(proc.stdout.strip())
    return (common if common.is_absolute() else REPO / common).resolve() / "agent-queue.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, help="shared local queue state file")
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("list")
    show.add_argument("--json", action="store_true")
    for command in ("reserve", "prepare", "review", "wait-runtime", "release"):
        p = sub.add_parser(command)
        for flag in ("task", "owner", "worktree"):
            p.add_argument("--" + flag, required=True)
        if command == "reserve":
            p.add_argument("--path", action="append", required=True)
        if command == "review":
            p.add_argument("--technical", required=True)
            p.add_argument("--semantic", required=True)
        if command == "wait-runtime":
            p.add_argument("--reason", required=True)
    args = parser.parse_args()
    # Always validate acceptance state before reading or modifying operational state.
    tasks = manifest(progress.evaluate(progress.ROOT), progress.read(progress.ROOT / "coverage/implementation.json"),
                     progress.read(progress.ROOT / "coverage/progress.json"))
    state_path = (args.state or default_state()).resolve()
    check(state_path != (progress.ROOT / "coverage/progress.json").resolve(), "queue state cannot be progress.json")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(state_path) + ".lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = progress.read(state_path) if state_path.exists() else {"version": 1, "reservations": {}}
        validate_state(state, tasks)
        if args.command == "list":
            add_availability(tasks, state)
            result = {"tasks": tasks, "reservations": {key: dict(rec, stale_reason=stale_reason(key, rec, tasks)) for key, rec in state["reservations"].items()}, "fronts": sorted(set(FRONTS.values())),
                      "review": {"model": "Sol 6.2", "effort": "high", "kinds": ["technical", "semantic"]}}
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                for key, rec in state["reservations"].items():
                    print(f"reservation {key} {rec['status']} {stale_reason(key, rec, tasks) or 'current'}")
                for key, task in tasks.items():
                    if task["available"]:
                        print(f"{task['front']} {task['kind']} {'early-preparation' if task['early_preparation'] else 'acceptance-dependencies-satisfied'} {key} {task['title']}")
        else:
            mutate(state, tasks, args)
            with tempfile.NamedTemporaryFile("w", dir=state_path.parent, delete=False, encoding="utf-8") as temp:
                try:
                    json.dump(state, temp, ensure_ascii=False, indent=2)
                    temp.write("\n")
                    temp.flush()
                    os.fsync(temp.fileno())
                    os.replace(temp.name, state_path)
                finally:
                    if os.path.exists(temp.name):
                        os.unlink(temp.name)
            print(args.command + " " + args.task)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print("agent-queue: " + str(exc), file=sys.stderr)
        sys.exit(1)
