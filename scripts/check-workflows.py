"""Check CI inventory and dispatch boundaries for this fork."""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def check_steps(root, steps, name):
    for step in steps:
        if "uses" not in step:
            continue
        ref = step["uses"]
        if re.fullmatch(r"\./\.github/actions/[\w-]+", ref):
            if not (root / ref / "action.yml").is_file():
                raise ValueError(f"{name}: missing action {ref}")
        elif not (
            re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref)
            or re.fullmatch(r"nix-community/cache-nix-action/(?:restore|save)@[0-9a-f]{40}", ref)
        ):
            raise ValueError(f"{name}: unpinned or unsupported action {ref}")
        if ref.startswith("actions/checkout@") and "repository" in step.get("with", {}):
            raise ValueError(f"{name}: checkout must use the current repository")


def check(root):
    inventory = json.loads((root / "openspec/coverage/workflows.json").read_text())
    workflows = root / ".github/workflows"
    files = {p.name: p for p in workflows.iterdir() if p.suffix in (".yaml", ".yml")}
    if set(inventory) != set(files):
        raise ValueError("Unclassified or missing workflows")
    for path in (root / ".github/actions").glob("*/action.yml"):
        action = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        check_steps(root, action["runs"]["steps"], path.name)
    for name, path in files.items():
        config = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        events = sorted(config["on"])
        jobs = config["jobs"]
        runners = sorted({str(j["runs-on"]) for j in jobs.values()})
        policy = inventory[name]
        if events != policy["events"] or runners != policy["runners"]:
            raise ValueError(name + " event/runner drift")
        manual = policy["category"] == "maintenance" or any(
            "self-hosted" in runner for runner in runners
        )
        if manual and events != ["workflow_dispatch"]:
            raise ValueError(name + " requires manual dispatch")
        if config.get("permissions") != {"contents": "read"}:
            raise ValueError(name + " requires read-only permissions")
        for job in jobs.values():
            if "permissions" in job:
                raise ValueError(name + " unexpected job permissions")
            check_steps(root, job["steps"], name)
            deps = job.get("needs", [])
            if isinstance(deps, str):
                deps = [deps]
            if not set(deps) <= jobs.keys():
                raise ValueError(name + " unknown job dependency")
    print(len(inventory), "workflows classified")


if __name__ == "__main__":
    check(ROOT)
