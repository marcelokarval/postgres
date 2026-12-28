# Resultados sanitizados — execução 51905165967, tentativa 2

## Etapas observadas

| Etapa | Comando | Resultado observado | Tempo (s) |
|---|---|---|---:|
| 00-sources | `python3 scripts/check-pg18-sources.py` | DONE | 18 |
| 01-psql_18_bin | `nix build .#psql_18/bin -L` | DONE | 3 |
| 02-psql_18_slim_bin | `nix build .#psql_18_slim/bin -L` | DONE | 4 |
| 03-ext-pg_jsonschema | `nix build .#checks.x86_64-linux.ext-pg_jsonschema -L` | DONE | 4084 |
| 04-ext-pgaudit | `nix build .#checks.x86_64-linux.ext-pgaudit -L` | DONE | 214 |
| 05-ext-pg18-pgmq | `nix build .#checks.x86_64-linux.ext-pg18-pgmq -L` | DONE | 5 |
| 06-ext-pg18-postgis | `nix build .#checks.x86_64-linux.ext-pg18-postgis -L` | DONE | 4 |
| 07-ext-vector | `nix build .#checks.x86_64-linux.ext-vector -L` | DONE | 346 |
| 08-ext-pg_cron | `nix build .#checks.x86_64-linux.ext-pg_cron -L` | DONE | 229 |
| 09-ext-pg_net | `nix build .#checks.x86_64-linux.ext-pg_net -L` | DONE | 263 |
| 10-check-psql_18 | `nix build .#checks.x86_64-linux.psql_18 -L` | DONE | 33 |
| 11-check-psql_18_slim | `nix build .#checks.x86_64-linux.psql_18_slim -L` | DONE | 8786 |
| 12-check-postgresql_18_debug | `nix build .#checks.x86_64-linux.postgresql_18_debug -L` | DONE | 3 |
| 13-check-postgresql_18_src | `nix build .#checks.x86_64-linux.postgresql_18_src -L` | DONE | 5 |
| 14-docker-build | `docker build (Dockerfile-18; argumentos do script)` | DONE | 404 |
| 15-docker-image-test | `nix run .#docker-image-test-pg18 -- --no-build --image-tag pg-docker-test:18 Dockerfile-18` | DONE | 41 |

Comandos de orquestração: `scripts/validate-pg18.sh --phase sources --skip-docker-build --skip-docker-test`; o mesmo comando com `--phase full`, `slim`, `checks-extensions`, `checks-pgmq`, `checks-postgis` e `checks-packages`; e `scripts/validate-pg18.sh --skip-nix-builds` com `PG18_DOCKER_NIX_SEED=1` para Docker. As etapas foram distribuídas entre jobs; não são prova de uma invocação única completa.

## Testes pg_regress no runtime Docker

| Nº | Teste | Resultado | Tempo (ms) |
|---:|---|---|---:|
| 1 | auth | PASS | 37 |
| 2 | docs-array-test | PASS | 68 |
| 3 | docs-connections | PASS | 31 |
| 4 | docs-enums | PASS | 130 |
| 5 | docs-full-text-search | PASS | 47 |
| 6 | docs-functions | PASS | 798 |
| 7 | docs-indexes | PASS | 43 |
| 8 | docs-json | PASS | 22 |
| 9 | docs-partitioning | PASS | 56 |
| 10 | docs-tables-and-data | PASS | 110 |
| 11 | docs-triggers | PASS | 100 |
| 12 | docs-webhooks | PASS | 63 |
| 13 | enable_tracking | PASS | 17 |
| 14 | evtrigs | PASS | 15 |
| 15 | extensions_schema | PASS | 14 |
| 16 | http | PASS | 1038 |
| 17 | hypopg | PASS | 19 |
| 18 | index_advisor | PASS | 47 |
| 19 | pg-safeupdate | PASS | 20 |
| 20 | pg_graphql | PASS | 414 |
| 21 | pg_hashids | PASS | 17 |
| 22 | pg_jsonschema | PASS | 82 |
| 23 | pg_net | PASS | 16 |
| 24 | pg_partman | PASS | 96 |
| 25 | pg_plan_filter | PASS | 21 |
| 26 | pg_repack | PASS | 22 |
| 27 | pg_tle | PASS | 54 |
| 28 | pgaudit | PASS | 132 |
| 29 | pgbouncer | PASS | 43 |
| 30 | pgroonga | PASS | 99 |
| 31 | pgrouting | PASS | 94 |
| 32 | pgsodium | PASS | 30 |
| 33 | pgtap | PASS | 34 |
| 34 | postgis | PASS | 146 |
| 35 | postgres_fdw | PASS | 17 |
| 36 | realtime | PASS | 15 |
| 37 | storage | PASS | 87 |
| 38 | supautils_reserved_roles | PASS | 16 |
| 39 | vault | PASS | 33 |
| 40 | wal2json | PASS | 61 |
| 41 | z_17_pgvector | PASS | 34 |
| 42 | z_17_rum | PASS | 196 |
| 43 | z_18_common_roles | PASS | 33 |
| 44 | z_18_docs-cascades-deletes | PASS | 370 |
| 45 | z_18_ext_interface | PASS | 108 |
| 46 | z_18_pg_stat_monitor | PASS | 16 |
| 47 | z_18_pgmq | PASS | 79 |
| 48 | z_18_plpgsql-check | PASS | 34 |
| 49 | z_18_roles | PASS | 38 |
| 50 | z_18_security | PASS | 20 |

## SHA-256 dos arquivos originais dentro dos artefatos

Hashes calculados sobre os bytes originais, antes da sanitização. Arquivos vazios são preservados na relação; logs brutos não foram incluídos.

| Artefato | Arquivo | SHA-256 |
|---|---|---|
| sources | `00-sources.log` | `eb344223c1bb87ebdd62b67f6d7c76d1f6964d68232169611adb60cd1cc0c4d6` |
| sources | `summary.txt` | `42dd60a4d7e34fa38600febf25761f272fb2537d0df11aed93df6a730134cb01` |
| full | `01-psql_18_bin.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| full | `summary.txt` | `8638a7dd730977a26f3931a40474a5170971ecdabb030e9073597e856f3ac9ff` |
| slim | `02-psql_18_slim_bin.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| slim | `summary.txt` | `06aecc4d5793d70138df5e9b25a46aa89d67d1dc2cb32fb1a7472262b5e764a3` |
| extensions | `03-ext-pg_jsonschema.log` | `840a2ce92724995c886f6931911d77d1cbc1bbdf18aba23fa6e7453a4ae54feb` |
| extensions | `04-ext-pgaudit.log` | `c9aff2d5d0e0954c7cae7e7484b0ea616caec570eba49720e3cbc4f637092ec1` |
| extensions | `07-ext-vector.log` | `f5ff460f88bb9a1beb8c7cf74ec8875b45369cd0cf232af4940809692468d032` |
| extensions | `08-ext-pg_cron.log` | `bd0cbcd5afd02739c00e27d3ffaf988977fb218f739229305d52db51524588d5` |
| extensions | `09-ext-pg_net.log` | `f5a118dd257b7fab2f0c80b14bdab7f034f3135d6dd166b0ea3a967bdd11ea2c` |
| extensions | `summary.txt` | `c2ec2c04c5b2c7c1e166b397f90b13d3d0d7c6d26f583aa2ff50bf6167e66af8` |
| pgmq | `05-ext-pg18-pgmq.log` | `36946bad1a0043137a6497ad02145b1aa177d98757a6a95ce9131b72f3d20665` |
| pgmq | `summary.txt` | `e164aa6af56e480d332749720cca831be8509d1387950d95a1f4893bffbea090` |
| postgis | `06-ext-pg18-postgis.log` | `3427c0a91d58b78dee5f63e8cfd7667e3afdfd3c55a6a69c30ca986a3ae17048` |
| postgis | `summary.txt` | `6c5c786fe08855d3d3f67d333d5851c442306fdf19b5ae9ebdca471aef7027bb` |
| packages | `10-check-psql_18.log` | `5df5c30bb382b7da027f553aab44294874b973ef567743ac1591cdb8d7eb98f3` |
| packages | `11-check-psql_18_slim.log` | `7dddcd85610cf4f9601bff54b11f1b2750351748343509603992aa0b38702ac3` |
| packages | `12-check-postgresql_18_debug.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| packages | `13-check-postgresql_18_src.log` | `9159ef11f540e44bc5631ebf02edf22a4584707e8cefd5f0da4e1959d198fd7b` |
| packages | `summary.txt` | `67c366f833b875ead3d42b24243fea3aadec4cee5813603e3ca3ddc0d6452a8b` |
| docker | `14-docker-build.log` | `dc873f0065a3e035ac72bd10936bffd5906a27392c08d6b58b7bc73d70a0b65c` |
| docker | `15-docker-image-test.log` | `b8f4a150d0ef93acad18cfe70c4e9f9585c468f83c719c8037607d00e092ee53` |
| docker | `summary.txt` | `17d06530207c94a40bf54cf0495ee3af067ebd65aa3c55f1edd6e526243eddd7` |
