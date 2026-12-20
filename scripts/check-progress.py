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


# Exact immutable snapshots, not a general exemption for old-shaped records.
LEGACY = {'add-platform-baseline/1.1': 'f383510f6307a20659cb1e53543f070471f23d5ddbbb08315638222d316dad2f', 'add-platform-baseline/1.2': '2622f4a85557dc20d3ce5c8a87aef63fb99f4635eba4803b104f7b9f028da6f6', 'add-platform-baseline/1.3': 'c884e5e7028f54eef9af6449bbae27ccb2b53717dd0498009492207906ce9ee9', 'add-platform-baseline/2.1': 'c4c3c40f5dcd0f35c0a5ce0e8a062ec7c83e9c56b81303d886547c129e8a7741', 'add-platform-baseline/2.2': '2795ce1c5826f27290f0a7c550dd3466411dac80197a410dafd4682c812e647e', 'add-platform-baseline/2.3': 'f73dfa95d3279586373b820388459c29ca9340cc56937029cfe9fd59141464ac', 'add-platform-baseline/3.1': '7b5ad3da45b436ebcfac5baaae9ee4e503839e851bcb1f9042477b1f8d421cc8', 'add-platform-baseline/3.2': '2001b4bcff8aab20a819199b313686ed26ac1a87e87f2278b05771d21c2de61c', 'add-platform-baseline/3.3': '72b669e5ada21c1b599f1a5cd295f2fbb3e37052468be1c97801830cc9fe6471', 'add-fastapi-contracts/1.1': 'cd8934a6974dc606ba2c9e012c9fc41d8eabe5d16099b3617b8038213bfa2f88', 'add-fastapi-contracts/1.2': 'bed47fb0e1c6cf700277ac050fbb14327bcf137fc086333ed1488546e4a69c25', 'add-fastapi-contracts/2.1': 'cd38cce812d7ec88de52c7945202985cb91880a6a9918ef7bad272381636c080', 'add-pglite-agent-labs/1.1': 'f1744a123696d8f2c335647c961b3f4f084dc42893e09760687677d90cb39d3a', 'add-pglite-agent-labs/1.2': 'e5d5e97d6d68e623c3c27d335b1cc67fc0394c1a88232fc3d020ea2039ba8c64', 'add-pglite-agent-labs/1.3': 'aef2a4c75080eea352553a40e3d992f719428de3e8c16a6a44fa56e0bf700d35', 'add-fastapi-contracts/3.1': '471312fa8133572718818e3b5b7280a470825e3c030be630e36dd5d9d166134c'}

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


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
                    mock_rules = ("BR-EXISTENCE", "BR-EXISTSCOPE", "BR-EXISTLIFE", "BR-FIXTURECAT",
                                  "BR-PYDVALID", "BR-SDKDRIFT", "BR-MOCK")
                    early = {rid: reviews["rules"][rid]["sha256"] for rid in mock_rules}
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


def validate_record(root, task, record, key=None):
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
    if state in {"REVIEWED", "DONE"} and LEGACY.get(key) == digest(record):
        reviewer = record.get("reviewer", "").strip().casefold()
        require(reviewer and reviewer != record["owner"].strip().casefold(), "independent reviewer")
        require(record.get("reviewed_commit") == sha and record.get("verdict") == "APPROVED", "review")
    elif state in {"REVIEWED", "DONE"}:
        # The reviewed paths are an explicit boundary; compare both Git and worktree.
        scope = record.get("scope")
        require(isinstance(scope, dict) and scope, "review scope")
        repo = root.parent.resolve()
        if key:
            matches = [(rid, entry) for rid, entry in read(root / "coverage/scope.json").items()
                       if entry[3] + "/" + entry[5] == key]
            if matches:
                _, entry = matches[0]
                base = root / "changes" / entry[3]
                if not base.exists():
                    archived = list((root / "changes/archive").glob("????-??-??-" + entry[3]))
                    require(len(archived) == 1, "rule scope")
                    base = archived[0]
                spec_path = (base / "specs" / entry[4] / "spec.md").relative_to(repo).as_posix()
                require(spec_path in scope, "rule spec missing from scope")
        for path, expected_hash in scope.items():
            require(isinstance(path, str) and path and not Path(path).is_absolute(), "scope path")
            target = (repo / path).resolve()
            require(target.is_relative_to(repo) and target.is_file(), "scope path")
            require(isinstance(expected_hash, str) and re.fullmatch("[0-9a-f]{64}", expected_hash), "scope hash")
            committed = subprocess.run(["git", "show", sha + ":" + path], cwd=repo, capture_output=True)
            require(committed.returncode == 0 and hashlib.sha256(committed.stdout).hexdigest() == expected_hash,
                    "scope commit drift")
            require(hashlib.sha256(target.read_bytes()).hexdigest() == expected_hash, "scope worktree drift")
        executor = record.get("executor")
        require(isinstance(executor, dict), "executor")
        require(executor.get("name") == record["owner"] and
                executor.get("model") == "Terra 6.1" and executor.get("effort") == "high", "executor identity")
        require(isinstance(executor.get("worktree"), str) and executor["worktree"].strip(), "executor worktree")
        reservation = record.get("reservation")
        require(isinstance(reservation, dict) and reservation.get("owner") == record["owner"] and
                reservation.get("worktree") == executor["worktree"] and
                reservation.get("phase") == "before-implementation", "scope reservation")
        reserved = reservation.get("paths")
        require(isinstance(reserved, list) and reserved and all(isinstance(p, str) for p in reserved)
                and len(reserved) == len(set(reserved)) and set(reserved) <= scope.keys(), "scope reservation paths")
        opinions = record.get("reviews")
        require(isinstance(opinions, list) and len(opinions) == 2, "two reviews required")
        require(all(isinstance(opinion, dict) for opinion in opinions), "review format")
        require({opinion.get("kind") for opinion in opinions} == {"technical", "semantic"}, "review kinds")
        names = []
        for opinion in opinions:
            for field in ("reviewer", "model", "effort"):
                require(isinstance(opinion.get(field), str) and opinion[field].strip(), "review " + field)
            names.append(opinion["reviewer"].strip().casefold())
            require(opinion["model"].strip().casefold() == "sol 6.2" and
                    opinion["effort"].strip().casefold() == "high", "designated review model unavailable")
            require(opinion.get("verdict") == "APPROVED", "review verdict")
            require(opinion.get("commit") == sha, "review commit")
            require(opinion.get("fingerprint") == task["fingerprint"], "review fingerprint")
            require(opinion.get("results_sha256") == digest(results), "review evidence")
            require(opinion.get("scope_sha256") == digest(scope), "review scope binding")
            cases = opinion.get("cases")
            require(isinstance(cases, list) and len(cases) == len(expected) and
                    all(isinstance(c, dict) and c.get("verdict") == "APPROVED" for c in cases) and
                    {(c.get("case"), c.get("level")) for c in cases} == expected,
                    "review scenario coverage")
        require(len(set(names + [record["owner"].strip().casefold()])) == 3, "independent reviewers")


def evaluate(root):
    tasks = plan(root)
    for archived in (root / "changes/archive").glob("????-??-??-*"):
        group = archived.name[11:]
        group_tasks = [task for key, task in tasks.items() if key.startswith(group + "/")]
        if group_tasks:
            require(all(task["checked"] for task in group_tasks), group + " archive with open tasks")
    records = read(root / "coverage/progress.json")
    require(records.keys() <= tasks.keys(), "orphan record")
    for key, task in tasks.items():
        record = records.get(key)
        ready = all(tasks[d]["checked"] for d in task["requires"])
        state = "READY" if ready else "TODO"
        if record is not None:
            validate_record(root, task, record, key)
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
