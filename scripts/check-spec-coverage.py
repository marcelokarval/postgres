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
PIN = "9fef37f5759923ab67c1e67870fd09f9f4b0cb1af16864e1e3a70cccf0cac449"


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
    groups = {(v[3], v[4]) for v in baseline.values()}
    parents = set()
    found = {}
    tasks = set()
    lines = ["# Matriz de rastreabilidade • Wave 0.1", "",
             "Gerada por scripts/check-spec-coverage.py. IDs OK e EX são testes planejados.",
             "O estado das provas reais pertence ao relatório da mudança.", "",
             "| Auditoria | Requisito | Regra | Cenários e testes previstos | Tarefa | Nível |",
             "|---|---|---|---|---|---|"]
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
            if not key.startswith("BR-"):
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
            row = task_map.get(task, "")
            require(row.startswith("["+key+"] ") and key+"-OK" in row and key+"-EX" in row
                    and lvl in row and task_text.count("["+key+"]") == 1, key + " task")
            require((change, task) not in tasks, "reused task")
            tasks.add((change, task))
            found[key] = src
            title = block.splitlines()[0]
            link = "../"+str(sp.relative_to(root))
            todo = "../"+str(tp.relative_to(root))
            lines.append(f"| {src} | {parent} | [{title}]({link}) | {key}-OK / {key}-EX | "
                         f"[{change} {task}]({todo}) | {lvl} |")
        require(Counter(re.findall(r"\[(BR-[A-Z0-9]+)\]",task_text)) ==
                Counter(k for k in ids if k.startswith("BR-")), change + " orphan task")
    require(parents == {v[1] for v in baseline.values()}, "Unmapped parent")
    require(found.keys() == baseline.keys(), "Missing rules " + str(baseline.keys()-found.keys()))
    lines += ["", f"Escopo fechado • {len(ORIGINS)} origens, {len(parents)} requisitos gerais, "
              f"{len(found)} regras, {2*len(found)} cenários detalhados e {len(tasks)} tarefas vinculadas. "
              "Cobertura documental 100%."]
    return "\n".join(lines)+"\n"


def check(root, write=False):
    matrix = build(root)
    dest = root / "coverage/matrix.md"
    if write:
        dest.write_text(matrix)
    require(dest.read_text() == matrix, "Stale matrix, rerun with --write")
    return matrix.splitlines()[-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    print(check(ROOT, parser.parse_args().write))
