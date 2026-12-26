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

The source audit precedes parallel full and slim builds. The four parallel check groups start after the build matrix finishes; they still run after build failure if the audit passed and the workflow was not cancelled. The groups cover eleven checks: `checks-extensions` runs the existing legacy upgrade checks for pg_jsonschema, pgaudit, vector, pg_cron and pg_net; `checks-pgmq` and `checks-postgis` run independent PG18 cluster smokes; `checks-packages` runs the full, slim, debug and source package checks. Each job has its own 360-minute limit and unique log artifact. Matrix fail-fast is disabled so one failure does not cancel the other validations. Docker runtime runs only after the source audit, both builds and every check group succeed, unless disabled on manual dispatch. `summary.txt` reports elapsed time, disk and memory at each command boundary and every 60 seconds during a command. A forcibly cancelled active job may not upload its latest log.

Build and check jobs restore the Nix store with `nix-community/cache-nix-action` pinned to commit `7df957e333c1e5da7721f60227dbba6d06080569` (v7). Successful pull request jobs save caches in the pull request merge-ref scope; subsequent runs of that pull request can restore them. Successful push or manual jobs on `develop` also save caches in that branch scope. Pull requests may restore caches accessible under GitHub's branch cache rules, but their caches cannot be restored by `develop` or other pull requests. The workflow never uses `pull_request_target`. Keys include the Nix version, runner OS, lock hash, run, attempt and phase, preventing concurrent save collisions. Build jobs can restore a prefix-matched snapshot; check jobs request the full build cache from the same run and attempt, with a cold fallback. The snapshot may contain only part of the graph. The upstream action supports daemon-based Nix installations; this repository’s official installer path still needs confirmation in a live Actions run. Cache steps are best-effort and report failures as warnings. GitHub cache storage quotas, eviction, archive size and transfer time can prevent reuse; a miss is a cold build, not a validation failure. Nix still evaluates and executes the same checks on a cache hit. The cache also contains store build inputs and must not contain secrets.

For individual phases use `scripts/validate-pg18.sh --phase PHASE --skip-docker-build --skip-docker-test`, with `sources`, `full`, `slim`, `checks`, `checks-extensions`, `checks-pgmq`, `checks-postgis` `checks-packages`, or the explicit manual `checks-legacy-upgrades` (legacy PGMQ and PostGIS upgrade VMs) as PHASE. The original invocation without `--phase` runs the PG18 validation sequence, and `checks` runs all eleven selected checks. PG18 smokes create the extension on a temporary cluster and exercise PGMQ send/read/archive or PostGIS geometry/SRID; they do not replace legacy upgrade proofs. See [Nix reuse](operations/nix-reuse.md). Phases are independent commands; running one alone does not establish that earlier phases passed.

## Diagnosing daemon disconnections

Run 50806187079 ended three checks (pgmq, postgis and packages) with a Nix daemon disconnection with pgRouting 3.4.1 derivations active. The packages job failed at check 10 and did not reach checks 11–13. Before the last failure, the 15 GiB runner had exhausted its 3 GiB swap; memory and swap use dropped sharply after each failure, with approximately 50 GiB disk free. Concurrent C++ compilation and memory pressure are a plausible cause, not proof of an OOM kill: those artifacts contain no kernel or daemon evidence establishing the cause.

The hosted installer now schedules one derivation at a time, and pgRouting compiles with one build core. Other derivations and all checks remain in the graph. This reduces peak concurrency but can lengthen cold builds and does not guarantee that a 360-minute job or available memory will suffice. Local configurations retain their own job limits; the dedicated self-hosted workflow sets its own bounded values. Validate the change with a fresh hosted run; do not infer success from the mitigation.

On a failed Nix command, validation writes a best-effort `NN-name-nix-diagnostics.txt` alongside the command log, containing recent Nix daemon journal lines and filtered kernel memory/OOM events. Missing permissions, unavailable journald, timeouts, or a killed runner may leave no useful evidence. The original failure exit code is retained. Compare timestamps and process names before attributing an OOM event to a build; no event does not rule out resource exhaustion. Logs may contain host details, so review them before sharing.


## Confirmed hosted OOM and mitigation

Two later hosted-job artifacts, `job17464821441` (pgmq) and `job17464735798` (postgis), contain kernel and systemd diagnostics confirming that the OOM killer killed `nix-daemon` while GDAL compilation was active, despite `max-jobs = 1`. These are failure observations, not successful builds.

For the hosted PG18 build, check and Docker-runtime jobs, the installer restricts Nix build cores to one and adds a separate 16 GiB swapfile only on GitHub-hosted Linux. It chooses `/mnt` when present, otherwise `RUNNER_TEMP`, and checks free space on that filesystem with a 2 GiB reserve. It creates an exclusive private file using zero-filled allocated blocks, refuses to overwrite an existing file and leaves pre-existing swap active. An already active managed swapfile is reused. The Docker builder also restricts Nix jobs and cores; its process uses host swap. The maintenance job and self-hosted workflow do not receive this swap; self-hosted has its own bounded core setting. This can extend builds; allocation failure, insufficient space or OOM still fails the job.

Rerun the affected jobs and inspect diagnostics and elapsed time. Record cache hit/miss and whether GDAL actually compiled: a warm cache can bypass the failing work and cannot alone verify this mitigation. Cold and warm builds and required checks remain necessary for the relevant acceptance gates. No new successful runtime, KVM, or release proof is implied.
