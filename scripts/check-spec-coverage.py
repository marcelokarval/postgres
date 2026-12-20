"""Verify the approved Wave 0.1 scope and render its traceability matrix."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "openspec"
ORIGINS = {f"DIST-{i:02}" for i in range(1, 11)} | set(
    "DDL-01 DDL-02 EVT-01 EVT-02 EVT-03 QUE-01 QUE-02 QUE-03 QUE-04 "
    "WF-01 API-01 DEV-01 AI-01".split()
)
PIN = "063f8d507dd7086dd267a7bc3ba47bb74c53a355a13278d572ede82d18eb2d69"
BASELINE_PIN = "9fef37f5759923ab67c1e67870fd09f9f4b0cb1af16864e1e3a70cccf0cac449"
DECISIONS_PIN = "e0d64a3c8965f95b67fbac59b3e0194ae50eef865994c7f88c57a491c8808b13"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate scope key")
    return result


def build(root):
    raw = (root / "coverage/scope.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PIN, "Scope changed: review baseline")
    baseline = json.loads(raw, object_pairs_hook=unique)
    require({r[0] for r in baseline.values()} == ORIGINS, "Missing audit source")
    old_raw = (root / "coverage/scope-v1.json").read_bytes()
    require(hashlib.sha256(old_raw).hexdigest() == BASELINE_PIN, "Historical scope changed")
    old = json.loads(old_raw, object_pairs_hook=unique)
    require(all(baseline.get(k) == v for k, v in old.items()), "Original mapping removed or changed")
    prior_raw = (root / "coverage/scope-v2.json").read_bytes()
    require(hashlib.sha256(prior_raw).hexdigest() ==
            "7b4692d60ec0b516b707582c59c59fe7e538df610d103a011f2ed0e4dc3c364e", "Wave 0.1 drift")
    prior = json.loads(prior_raw, object_pairs_hook=unique)
    require(all(baseline.get(k) == v for k, v in prior.items()), "Wave 0.1 mapping removed or changed")
    decision_raw = (root / "coverage/decisions.json").read_bytes()
    require(hashlib.sha256(decision_raw).hexdigest() == DECISIONS_PIN, "Approved decisions changed")
    approval = json.loads(decision_raw, object_pairs_hook=unique)
    decisions = approval["decisions"]
    require(set(decisions) == {f"D{i:02}" for i in range(1, 19)}, "Decision catalog incomplete")
    doc = (root / "coverage/decisions.md").read_text()
    for key, item in decisions.items():
        require(f"## {key} {item['title']}\n\n{item['policy']}" in doc, key + " decision text drift")
    semantic = json.loads((root / "coverage/semantic-review.json").read_text(), object_pairs_hook=unique)
    reviews = semantic["rules"]
    require(set(reviews) == set(baseline), "Semantic review scope mismatch")
    require(set(semantic["approved_decisions"]) == set(decisions), "Unreviewed decision")
    require(semantic["functional_evidence"] == "PENDING", "Documentary catalog cannot claim runtime PASS")
    used_decisions = set()
    groups = {(v[3], v[4]) for v in baseline.values()}
    parents = set()
    found = {}
    tasks = set()
    lines = ["# Matriz de rastreabilidade • Wave 0.3", "",
             "Gerada por scripts/check-spec-coverage.py. IDs OK e EX são testes planejados.",
             "Revisão autoral documental por ID e hash; evidências funcionais continuam pendentes.", "",
             "| Auditoria | Requisito | Regra | Decisões | Cenários e testes previstos | Tarefa | Nível inicial | Fase | Revisão |",
             "|---|---|---|---|---|---|---|---|---|"]
    for change, cap in sorted(groups):
        base = root / "changes" / change
        if not base.exists():
            archived = list((root / "changes/archive").glob("????-??-??-" + change))
            require(len(archived) == 1, change + " missing or ambiguous")
            base = archived[0]
        sp = base / "specs" / cap / "spec.md"
        tp = base / "tasks.md"
        task_text = tp.read_text()
        rows = re.findall(r"^- \[[ xX]\] (\d+\.\d+) (.+)$", task_text, re.M)
        require(len(rows) == len(dict(rows)), change + " duplicate task")
        task_map = dict(rows)
        require(len(rows) == 1 + sum(3 if not k.startswith("BR-") else 1
                for k in re.findall(r"^### Requirement: (\S+)", sp.read_text(), re.M)),
                change + " task count")
        blocks = re.split(r"^### Requirement: ", sp.read_text(), flags=re.M)[1:]
        ids = [b.split()[0] for b in blocks]
        require(len(ids) == len(set(ids)), change + " duplicate requirement")
        for block, key in zip(blocks, ids):
            require(" SHALL " in block, key + " missing SHALL")
            parts = re.split(r"^#### Scenario: ", block, flags=re.M)[1:]
            require(len(parts) >= 2, key + " missing pair")
            for part in parts:
                for kw in ("WHEN", "THEN"):
                    require(re.search(r"^- \*\*" + kw + r"\*\* \S.{5,}$", part, re.M),
                            key + " missing " + kw)
            digest = hashlib.sha256(("### Requirement: " + block).strip().encode()).hexdigest()
            if not key.startswith("BR-"):
                require(semantic["parents"].get(key) == digest, key + " stale parent review")
                require(key not in parents and " " + key + " " in task_text, key)
                require([p.splitlines()[0] for p in parts] ==
                        [key+" Aceite",key+" Exceção"], key+" macro cases")
                require(re.search(r"^## [0-9]+\. "+re.escape(key)+r" ",task_text,re.M),
                        key+" task group")
                parents.add(key)
                continue
            require(key in baseline and key not in found, key + " unexpected or duplicate")
            src, parent, lvl, group, capability, task = baseline[key]
            require((group, capability) == (change, cap) and parent in ids, key + " parent")
            require(f"Origem `{src}` · requisito `{parent}` · nível {lvl}." in block, key)
            require([p.split()[0] for p in parts] == [key+"-OK", key+"-EX"], key + " scenario IDs")
            require(parts[0].splitlines()[1:] != parts[1].splitlines()[1:], key + " same case")
            entry = reviews[key]
            ds = entry["decisions"]
            require(bool(ds) and set(ds) <= decisions.keys() and len(ds) == len(set(ds)),
                    key + " invalid decisions")
            require(entry["sha256"] == digest, key + " stale semantic review")
            require(entry["disposition"] == ("revised" if key in old else "added"),
                    key + " scope disposition")
            require(block.splitlines()[2] == "A plataforma SHALL cumprir a seguinte regra. " + entry["review_note"],
                    key + " inconsistent review note")
            require("Decisões ratificadas: " + ", ".join(ds) + "." in block,
                    key + " decision trace")
            used_decisions.update(ds)
            phase = entry["phase"]
            require(phase in {"0", "1", "2A + 2B", "3", "1-lab + 4", "5"}, key + " invalid phase")
            row = task_map.get(task, "")
            require("Fase " + phase + "; decisões " + ", ".join(ds) + "." in row,
                    key + " task phase or decision trace")
            require(row.startswith("["+key+"] ") and key+"-OK" in row and key+"-EX" in row
                    and lvl in row and task_text.count("["+key+"]") == 1, key + " task")
            require((change, task) not in tasks, "reused task")
            tasks.add((change, task))
            found[key] = src
            title = block.splitlines()[0]
            link = "../"+str(sp.relative_to(root))
            todo = "../"+str(tp.relative_to(root))
            decision_links = ", ".join(f"[{d}](decisions.md)" for d in ds)
            lines.append(f"| {src} | {parent} | [{title}]({link}) | {decision_links} | "
                         f"{key}-OK / {key}-EX | [{change} {task}]({todo}) | {lvl} | {phase} | revisada |")
        require(Counter(re.findall(r"\[(BR-[A-Z0-9]+)\]",task_text)) ==
                Counter(k for k in ids if k.startswith("BR-")), change + " orphan task")
    require(parents == {v[1] for v in baseline.values()} == set(semantic["parents"]), "Unmapped parent")
    require(used_decisions == set(decisions), "Decision without rule")
    require(found.keys() == baseline.keys(), "Missing rules " + str(baseline.keys()-found.keys()))
    lines += ["", f"Escopo fechado • {len(ORIGINS)} origens, {len(parents)} requisitos gerais, "
              f"{len(found)} regras, {2*len(found)} cenários detalhados e {len(tasks)} tarefas vinculadas. "
              "Cobertura estrutural 100%; revisão autoral por hash 100%; evidências funcionais pendentes."]
    return "\n".join(lines)+"\n"


def check(root, write=False):
    matrix = build(root)
    dest = root / "coverage/matrix.md"
    if write:
        dest.write_text(matrix)
    require(dest.read_text() == matrix, "Stale matrix, rerun with --write")
    import runpy
    progress = runpy.run_path(str(Path(__file__).with_name("check-progress.py")))
    progress["evaluate"](root)
    return matrix.splitlines()[-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    print(check(ROOT, parser.parse_args().write))
