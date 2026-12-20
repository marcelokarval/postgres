"""Check fork workflow inventory and dispatch boundaries."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def check(root):
    inventory = json.loads((root / "openspec/coverage/workflows.json").read_text())
    workflows = root / ".github/workflows"
    files = {p.name: p for p in workflows.iterdir() if p.suffix in (".yaml", ".yml")}
    if set(inventory) != set(files):
        raise ValueError("Unclassified or missing workflows")
    for name, path in files.items():
        text = path.read_text()
        config = yaml.load(text, Loader=yaml.BaseLoader)
        events = sorted(config["on"])
        jobs = config["jobs"]
        runners = sorted({str(j["runs-on"]) for j in jobs.values() if "runs-on" in j})
        policy = inventory[name]
        if events != policy["events"] or runners != policy["runners"]:
            raise ValueError(name + " event/runner drift")
        if policy["category"] == "manual-release-or-infra" and set(events) - {"workflow_dispatch", "workflow_call"}:
            raise ValueError(name + " automatic release")
        if text.count("supabase/postgres/.github/actions/shared-checkout@HEAD") != policy["legacy_checkout"]:
            raise ValueError(name + " upstream checkout")
        for job in jobs.values():
            deps = job.get("needs", [])
            if isinstance(deps, str):
                deps = [deps]
            if not set(deps) <= jobs.keys():
                raise ValueError(name + " unknown job dependency")
    legacy = [k for k, v in inventory.items() if v["legacy_checkout"]]
    print(len(inventory), "workflows classified")
    if legacy:
        total = sum(v["legacy_checkout"] for v in inventory.values())
        print(f"::warning::{total} legacy checkout references across {len(legacy)} workflows")
        for name in legacy:
            print(name, inventory[name]["category"], inventory[name]["legacy_checkout"])


if __name__ == "__main__":
    check(ROOT)
