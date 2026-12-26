"""Resolve pinned PG18 fetchers from the actual Nix graph before compiling."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# These sources live outside the extension version catalog.
EXTRA = {
    "supautils": "https://github.com/supabase/supautils/archive/",
    "postgresql": "mirror://postgresql/source/v18.7/postgresql-18.7.tar.bz2",
    "gdal": "https://github.com/OSGeo/gdal/archive/",
    "groonga": "https://packages.groonga.org/source/groonga/",
    "mecab": "https://raw.githubusercontent.com/supabase/mecab-naist-jdic/",
    "cargo-pgrx": "https://crates.io/api/v1/crates/cargo-pgrx/",
    "pgtap-patch": "https://github.com/theory/pgtap/pull/",
}
ORIGINS = {
    "pg_plan_filter": "pgexperts/pg_plan_filter",
    "safeupdate": "eradman/pg-safeupdate",
    "pgmq": "pgmq/pgmq",
    "index_advisor": "supabase/index_advisor",
}


LIBRARIES = {
    "pg_cron.so", "pg_net.so", "pgaudit.so", "vector.so", "pg_jsonschema.so",
    "postgis-3.so", "postgis_raster-3.so", "postgis_topology-3.so",
    "postgis_sfcgal-3.so", "address_standardizer-3.so", "wal2json.so",
}


def validate_library_map(value):
    seen = set()
    for line in value.splitlines():
        fields = line.split()
        if len(fields) != 2:
            raise ValueError("Malformed PG18 library map")
        name, source = fields
        if name in seen or name not in LIBRARIES:
            raise ValueError(f"Duplicate or unexpected PG18 library: {name}")
        if not re.fullmatch(r"/nix/store/[a-z0-9]{32}-[^/]+/lib/" + re.escape(name), source):
            raise ValueError(f"Unexpected PG18 library path: {name}")
        seen.add(name)
    if seen != LIBRARIES:
        raise ValueError(f"Missing PG18 libraries: {sorted(LIBRARIES - seen)}")


def select_sources(graph, catalog):
    expected = {
        (name, version): spec
        for name, versions in catalog.items()
        for version, spec in versions.items()
        if "18" in spec["postgresql"]
    }
    if not ORIGINS.keys() <= {name for name, _ in expected}:
        raise ValueError("Missing pinned PG18 extensions")
    found = set()
    selected = set()
    for drv, node in graph.items():
        digest = node["outputs"].get("out", {}).get("hash")
        attrs = node.get("structuredAttrs", node["env"])
        urls = attrs.get("urls", [])
        if not digest or not urls:
            continue
        if isinstance(urls, str):
            urls = urls.split()
        labels = {key for key, prefix in EXTRA.items()
                  if (urls[0] == prefix if key == "postgresql" else urls[0].startswith(prefix))}
        if "postgresql" in labels and digest != "sha256-RB365CgMrj4EJeX4dvgFWfsHMcFA8ariKz5aVNBBG/0=":
            raise ValueError("Unexpected PostgreSQL 18.7 source hash")
        for (name, version), spec in expected.items():
            if spec["hash"] != digest:
                continue
            if name in ORIGINS:
                rev = spec.get("rev", "")
                url = f"https://github.com/{ORIGINS[name]}/archive/{rev}.tar.gz"
                if not re.fullmatch(r"[0-9a-f]{40}", rev) or urls[0] != url:
                    raise ValueError(f"Unexpected {name} origin or revision")
            labels.add((name, version))
        if labels:
            found.update(labels)
            selected.add(f"/nix/store/{Path(drv).name}^out")
            print(digest, urls[0], flush=True)
    missing = (set(expected) | set(EXTRA)) - found
    if missing:
        raise ValueError(f"Missing fixed-output sources: {missing}")
    return sorted(selected)


def main():
    map_text = subprocess.check_output(
        ["nix", "eval", "--raw", "--no-write-lock-file", ".#pg18-docker-library-map.mapText"],
        cwd=ROOT, text=True,
    )
    validate_library_map(map_text)
    print(f"Validated PG18 library map: {len(LIBRARIES)} entries", flush=True)
    catalog = json.loads((ROOT / "nix/ext/versions.json").read_text())
    data = subprocess.check_output(
        ["nix", "derivation", "show", "--recursive", "--no-write-lock-file",
         ".#psql_18/bin", ".#psql_18_slim/bin"],
        cwd=ROOT,
    )
    graph = json.loads(data)["derivations"]
    sources = select_sources(graph, catalog)
    print(f"Checking {len(sources)} sources from {len(graph)} derivations", flush=True)
    subprocess.run(
        ["nix", "build", "--keep-going", "--no-link", "-L", *sources],
        check=True, cwd=ROOT,
    )


if __name__ == "__main__":
    main()
