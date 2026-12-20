# PG18 source audit

Use Linux x86_64, Python 3 and Nix 2.34.6 with flakes and nix-command. Run from the repository root.

```sh
python3 scripts/test-pg18-sources.py
python3 scripts/check-pg18-sources.py
scripts/validate-pg18.sh
```

The validation script runs the source check as `00-sources` before building PostgreSQL. With `--skip-nix-builds` the Docker job reuses the verdict of its prerequisite job. For a new checkout, keep the lockfile unchanged and use the public NixOS cache. The script reads the Nix 2.34 derivation JSON format.

## Audit of 2026-12-19

The combined full and slim PG18 graph contained 5,558 derivations. The preflight matches all 28 PG18 catalog entries by output hash and includes supautils, PostgreSQL, GDAL, Groonga, MeCab NAIST, cargo-pgrx and the normalized pgTAP patch. It requests those 35 fixed outputs with `--keep-going` and reports all selected URLs and hashes. The build still has to resolve the remaining transitive inputs and compile and test the binaries.

| Recipe | Finding | Resolution |
| --- | --- | --- |
| plan_filter | Library name used as repository name, HTTP 404 | pgexperts/pg_plan_filter at 5081a7b5 |
| safeupdate | Library name used as repository name, HTTP 404 | eradman/pg-safeupdate at 104f78d2 (1.4) |
| pgmq | Former tembo-io namespace | pgmq/pgmq at 885251cf (1.11.1) |
| index_advisor | Former olirice namespace | supabase/index_advisor at d3772355 (0.2.0) |
| mecab-naist-jdic | Archive depended on the main branch | Pinned a19e241d in the fetch URL |

All 29 direct extension archives were also checked separately against their declared digests, outside the build cache. Use `nix hash path` on the unpacked directory for GitHub fetchers, preserving executable bits and symlinks. Use `nix hash file` for the PostGIS and PGroonga tarballs. The source fixes retain the original hashes, extension names and versions. The revision fallback for older versions preserves their original tag scheme.

Among the 27 GitHub extension repositories, none was flagged archived at review time. The last push reported for michelp/pgjwt was 2023-03-02. Review compatibility before upgrades. This is a maintenance signal, not proof of abandonment. The other two sources are release archives from OSGeo and Groonga.

## Failure handling

1. Open `tmp/pg18-validation/00-sources.log` in the build artifacts. Compare the failing URL to the upstream project and the corresponding recipe. A cache hit alone does not prove that an origin is online.
2. Confirm the release commit and independently check the digest before changing a pin. Never replace a digest solely to silence a mismatch. Preserve the shared library name when a repository name differs.
3. Update the catalog and recipe together. Review the origin assertions in `scripts/check-pg18-sources.py` when adding versions or migrating repositories. Repeat the source check on a clean runner.
4. Require the full and slim builds, extension tests and Docker runtime before declaring functional success. This audit does not certify KVM availability, release parity or bit-for-bit image reproducibility.

## GitHub Actions execution

The build/check job has a 360-minute limit and exposes source audit, full build, slim build, and checks as separate sequential steps; each phase uploads its logs immediately. `summary.txt` reports elapsed time, disk and memory at each command boundary and every 60 seconds during a command. Artifacts from completed phases survive a later failure or cancellation, although a forcibly cancelled active phase may not upload its latest log.

The job restores the Nix store with `nix-community/cache-nix-action` pinned to commit `7df957e333c1e5da7721f60227dbba6d06080569` (v7). Successful pull request runs save caches in the pull request merge-ref scope; subsequent runs of that pull request can restore them. Successful push or manual runs on `develop` also save caches in that branch scope, after all checks. Pull requests may restore caches accessible under GitHub's branch cache rules, but their caches cannot be restored by `develop` or other pull requests. The workflow never uses `pull_request_target`. Keys include the Nix version, runner OS and lock hash; individual runs use distinct keys so later runs can restore the latest compatible snapshot. The upstream action supports daemon-based Nix installations; this repository’s official installer path still needs confirmation in a live Actions run. Cache steps are best-effort and report failures as warnings. GitHub cache storage quotas, eviction, archive size and transfer time can prevent reuse; a miss is a cold build, not a validation failure. Nix still evaluates and executes the same checks on a cache hit. The cache also contains store build inputs and must not contain secrets. The Docker runtime remains a separate required downstream job with its own timeout.

For individual build phases use `scripts/validate-pg18.sh --phase sources|full|slim|checks --skip-docker-build --skip-docker-test` in that order. The original invocation without `--phase` continues to run the complete sequence. Phases are independent commands; running one alone does not establish that earlier phases passed.
