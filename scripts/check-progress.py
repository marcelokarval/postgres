"""Derive task readiness and verify the evidence behind completion."""
import argparse
import hashlib
import json
import re
import subprocess
from graphlib import TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "openspec"
GOV, API, LAB = "add-platform-baseline", "add-fastapi-contracts", "add-pglite-agent-labs"
EVENT, OPS = "deliver-durable-events", "verify-platform-readiness"
W1 = ["make-ddl-installs-atomic", "enforce-domain-invariants", "harden-pg18-distribution"]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate field or task")
    return dict(pairs)


def read(path):
    return json.loads(path.read_text(), object_pairs_hook=unique)


def plan(root):
    scope = read(root / "coverage/scope.json")
    reviews = read(root / "coverage/semantic-review.json")
    tasks, endings = {}, {}
    for group in sorted({v[3] for v in scope.values()}):
        base = root / "changes" / group
        if not base.exists():
            matches = list((root / "changes/archive").glob("????-??-??-" + group))
            require(len(matches) == 1, group)
            base = matches[0]
        body = (base / "tasks.md").read_text()
        parents = dict(re.findall(r"^## (\d+)\. ([A-Z]+-[A-Z0-9]+) ", body, re.M))
        rows = re.findall(r"^- \[([ xX])\] (\d+\.\d+) (.+)$", body, re.M)
        endings[group] = group + "/" + rows[-1][1]
        for flag, num, title in rows:
            key = group + "/" + num
            section, item = num.split(".")
            rule = re.match(r"\[(BR-[A-Z0-9]+)\]", title)
            parent = parents.get(section)
            levels = ["T0"]
            cases = [key]
            deps = []
            if rule:
                rid = rule[1]
                _, parent, level, change, _, number = scope[rid]
                require((change, number) == (group, num), key)
                cases = [rid + "-OK", rid + "-EX"]
                levels = [level]
                digest = reviews["rules"][rid]["sha256"]
                deps = [group + "/" + next(s for s, p in parents.items() if p == parent) + ".3"]
                if group == API:
                    levels = ["T0", "T2"]
                if rid in {"BR-LEDGER", "BR-DRIFT", "BR-PROFILE"}:
                    levels = ["T0", "T2"]
            elif parent:
                digest = reviews["parents"][parent]
                if int(item) > 1:
                    deps = [group + "/" + section + "." + str(int(item) - 1)]
                if item == "3":
                    cases = [parent + "-OK", parent + "-EX"]
                    levels = ["T0" if group == GOV else "T1" if parent == "LAB-A" else "T2"]
            else:
                require(key == endings[group] and "Encerramento" in body, key)
                digest = "closure"
                deps = [k for k in tasks if k.startswith(group + "/")]
            phase = "0" if group == GOV else "1"
            if group == API:
                phase = "2A" if num in {"1.1", "1.2", "2.1", "3.1"} else "2B"
                if num in {"2.1", "3.1"}:
                    deps.append(API + "/1.2")
                if num == "3.1":
                    deps.append(API + "/2.1")
                    # The mock milestone carries scenario evidence before real jobs exist.
                    early = {rid: reviews["rules"][rid]["sha256"] for rid, info in scope.items()
                             if info[3] == API and (info[2] == "T0" or rid in {
                                 "BR-MOCK", "BR-PARITY", "BR-EXISTSCOPE", "BR-EXISTLIFE"})}
                    cases += [rid + suffix for rid in sorted(early) for suffix in ("-OK", "-EX")]
                    digest = hashlib.sha256(json.dumps([digest, early], sort_keys=True).encode()).hexdigest()
            elif group == LAB:
                phase = "1-lab" if parent == "LAB-A" else "4"
            elif group == EVENT:
                phase = "3"
            elif group == OPS:
                phase = "5"
            if group == GOV and section in {"2", "3"} and not rule:
                deps.append(GOV + "/1.3")
            require(key not in tasks, key)
            tasks[key] = dict(title=title, checked=flag != " ", phase=phase,
                              requires=deps, cases=cases, levels=levels, spec=digest)
    gates = {"0": [], "1": [endings[GOV]], "1-lab": [GOV + "/1.3"],
             "2A": [GOV + "/1.3"], "3": [API + "/3.1", *[endings[g] for g in W1]],
             "2B": [endings[EVENT]], "4": [LAB + "/1.3", endings[W1[0]], endings[W1[2]]],
             "5": [endings[API], endings[LAB], endings[EVENT]]}
    for key, task in tasks.items():
        task["requires"] = sorted(set(task["requires"] + gates[task["phase"]]))
        require(set(task["requires"]) <= tasks.keys(), key + " missing dependency")
        data = {k: v for k, v in task.items() if k != "checked"}
        task["fingerprint"] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    list(TopologicalSorter({k: v["requires"] for k, v in tasks.items()}).static_order())
    return tasks


def validate_record(root, task, record):
    state = record["state"]
    require(state in {"IN_PROGRESS", "IMPLEMENTED", "VERIFIED", "REVIEWED", "DONE", "BLOCKED"}, state)
    require(record.get("fingerprint") == task["fingerprint"], "stale evidence")
    for field in ["owner", "reason"] if state == "BLOCKED" else ["owner"]:
        require(isinstance(record.get(field), str) and record[field].strip(), field)
    if state in {"BLOCKED", "IN_PROGRESS"}:
        return
    sha = record.get("commit", "")
    require(re.fullmatch("[0-9a-f]{40}", sha), "commit")
    require(subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"],
                           cwd=root, capture_output=True).returncode == 0, "unknown commit")
    if state == "IMPLEMENTED":
        return
    results = record.get("results", [])
    expected = {(case, level) for case in task["cases"] for level in task["levels"]}
    require(len(results) == len(expected) and
            {(r["case"], r["level"]) for r in results} == expected, "case/level coverage")
    for result in results:
        require(result.get("status") == "PASS", "failed or blocked scenario")
        for field in ("command", "expected", "observed", "artifact", "environment"):
            require(isinstance(result.get(field), str) and result[field].strip(), field)
        if result["level"] == "T2":
            require(re.fullmatch("sha256:[0-9a-f]{64}", result.get("image", "")), "image digest")
        artifact = (root / "evidence" / result["artifact"]).resolve()
        require(artifact.is_relative_to(root.resolve() / "evidence") and artifact.is_file()
                and artifact.stat().st_size > 0, "missing artifact")
        require(hashlib.sha256(artifact.read_bytes()).hexdigest() == result.get("sha256"), "artifact drift")
    if state in {"REVIEWED", "DONE"}:
        reviewer = record.get("reviewer", "").strip().casefold()
        require(reviewer and reviewer != record["owner"].strip().casefold(), "independent reviewer")
        require(record.get("reviewed_commit") == sha and record.get("verdict") == "APPROVED", "review")


def evaluate(root):
    tasks = plan(root)
    records = read(root / "coverage/progress.json")
    require(records.keys() <= tasks.keys(), "orphan record")
    for key, task in tasks.items():
        record = records.get(key)
        ready = all(tasks[d]["checked"] for d in task["requires"])
        state = "READY" if ready else "TODO"
        if record is not None:
            validate_record(root, task, record)
            state = record["state"]
            require(ready or state == "BLOCKED", key + " dependencies incomplete")
        require(task["checked"] == (state == "DONE"), key + " checkbox/evidence mismatch")
        task["state"] = state
    return tasks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    tasks = evaluate(ROOT)
    ready = [k for k, t in tasks.items() if t["state"] == "READY"]
    print(json.dumps({"ready": ready, "tasks": tasks}, ensure_ascii=False, indent=2)
          if args.json else "READY " + ", ".join(ready))
