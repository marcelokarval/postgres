# AGENTS.md — PG18 Database-Centric Platform

<!-- pg18:authority -->
[OpenSpec](openspec/README.md) · [ADRs](docs/governance/index.md) · [Wave 0.3](docs/wave-0-3.md) · [Mocks](docs/contracts/mock-existence.md) · [PGlite Karval](docs/testing/capability-matrix.md)

RC1 local, base DDL e experimentos Prop4You têm aceites separados.
Consulte `python3 scripts/check-progress.py` antes de iniciar uma tarefa.

| Capacidade | Responsável | Estado | Evidência | SHA-256 da fonte (12) |
|---|---|---|---|---|
| [Plano de implementação OpenSpec](openspec/README.md) | Coordenação | proposed | Pendente | `c520082246f3` |
| [Instância única e federação futura](docs/governance/adrs/0001-instancia-federacao.md) | Coordenação | accepted | [Ver](openspec/changes/add-platform-baseline/specs/platform-governance/spec.md) | `3be8d8453eb5` |
| [Autoridade SQL e contrato HTTP](docs/governance/adrs/0002-autoridade-sql-http.md) | Coordenação | accepted | [Ver](openspec/coverage/decisions.md) | `e3ced77f9eb7` |
| [Extensões e camadas DDL](docs/governance/adrs/0003-extensoes-camadas.md) | Infraestrutura e Banco de dados | accepted | [Ver](database/ddl/base/README.md) | `54f559e588a0` |
| [RC1 pura PostgreSQL 18](docs/releases/18.0.0.001-karval-pure-rc1.md) | Infraestrutura | local-rc | [Ver](docs/pg18-rc-publish-postgrest-rls-final-report.md) | `9acc025f0f90` |
| [Substrato DDL base reutilizável](database/ddl/base/README.md) | Banco de dados | accepted | [Ver](docs/reports/pg18-ddl-base-lab-proof.md) | `1fb6bc57ef3c` |
| [DDL Prop4You e provas experimentais](database/ddl/projects/prop4you/README.md) | Banco de dados | experimental | [Ver](docs/reports/prop4you-sourcehub-matrix-ddl-lab-proof.md) | `aec9179230dc` |
| [Contratos e integração FastAPI](openspec/changes/add-fastapi-contracts/proposal.md) | API | proposed | Pendente | `5e3a04934130` |
| [Prova local PostgREST JWT e RLS](docs/pg18-rc-publish-postgrest-rls-final-report.md) | API | experimental | [Ver](docs/pg18-rc-publish-postgrest-rls-final-report.md) | `235b86053fe9` |
| [PGlite Karval](docs/testing/capability-matrix.md) | DevEx e QA | proposed | Pendente | `246befa97549` |
| [Existência de dados e SDKs](docs/contracts/mock-existence.md) | API | proposed | Pendente | `113630977459` |
| [Entrega coordenada por agentes](openspec/changes/optimize-agent-delivery/proposal.md) | Coordenação | proposed | Pendente | `4e9d4d423459` |
| [Governança da plataforma](openspec/changes/add-platform-baseline/proposal.md) | Coordenação | proposed | Pendente | `d83f1ff13a49` |
| [Laboratório T1 e paridade T2](openspec/changes/add-pglite-agent-labs/proposal.md) | DevEx e QA | proposed | Pendente | `7ae39b6a9824` |
| [Distribuição PG18](openspec/changes/harden-pg18-distribution/proposal.md) | Infraestrutura | proposed | Pendente | `06a1e0295b3b` |
| [Instalação atômica](openspec/changes/make-ddl-installs-atomic/proposal.md) | Ferramentas SQL | proposed | Pendente | `2d91651f3e6a` |
| [Invariantes de domínio](openspec/changes/enforce-domain-invariants/proposal.md) | Banco de dados | proposed | Pendente | `27c3713defc5` |
| [Eventos duráveis](openspec/changes/deliver-durable-events/proposal.md) | Assíncrono | proposed | Pendente | `41ae31468734` |
| [Prontidão da plataforma](openspec/changes/verify-platform-readiness/proposal.md) | Operações e QA | proposed | Pendente | `7379d6cc29ec` |
| [Guias de agentes](docs/platform/agents/README.md) | DevEx e QA | proposed | Pendente | `a1ab4bd049b0` |
| [Inventário da plataforma](docs/platform/inventory/README.md) | Infraestrutura | experimental | Pendente | `68b2c9277bca` |
| [Guia PGlite Karval](docs/testing/karval-pglite.md) | DevEx e QA | proposed | Pendente | `a44d8c455d56` |
| [Guia de mock FastAPI](docs/contracts/fastapi-mock.md) | API | proposed | Pendente | `127e6c9e831a` |
| [Guia SDK 2A](docs/contracts/sdk-2a.md) | API | proposed | Pendente | `0d62ca68210c` |
| [Guia das próximas ondas](docs/platform/next-waves.md) | Coordenação | proposed | Pendente | `8c6e3c836abb` |
| [Assets do laboratório Karval](docs/testing/karval-assets.md) | DevEx e QA | proposed | Pendente | `c7fa2d5f1cd3` |
| [Governança de documentação](docs/platform/governance-docs.md) | Coordenação | proposed | Pendente | `6f27e67eac01` |
| [Evidências de governança](docs/platform/governance-proof.md) | Coordenação | proposed | Pendente | `ab6516799c53` |
| [Resultados da Wave 0](docs/governance/encerramento-wave-0.md) | Coordenação | proposed | Pendente | `4a953d072520` |
| [Guia de ações PG18](docs/governance/pg18-actions.md) | Infraestrutura | proposed | Pendente | `e05da70f4b91` |
<!-- /pg18:authority -->

Status: ACTIVE_ENTRYPOINT
Audience: Hermes/Thor, Codex, Claude, Copilot and any other agent working in this repository.

## 1. Read this first

This repository is Karval's PostgreSQL 18 database-centric fork/original line derived from the open-source `supabase/postgres` image recipe.

Before changing anything, read in this order:

1. `README.md`
2. `llms.txt`
3. `llms-full.txt`
4. `docs/canonical-docs-index.md`
5. The task-specific docs listed by the canonical index.

Do not rely on chat memory alone. The repository docs are the operational source of truth.

## 2. Branch policy

The primary branch for this fork is `develop`.

Current PG18 work may happen on topic branches, but final accepted work should be merged/fast-forwarded into `develop` when verified.

Do not assume `main` exists or is canonical.

## 3. Current release identity

Current pure PG18 release:

```text
18.0.0.001-karval-pure-rc1
```

Meaning of pure:

- PostgreSQL 18 image/stack base.
- Supabase-style curated compiled extension surface.
- Local PostgREST/JWT/RLS proof.
- Local realtime v2 proof.
- HTML proof.
- No Prop4You/project DDL installed.
- No Strapi database.
- No production/VPS claim.

Release notes:

```text
docs/releases/18.0.0.001-karval-pure-rc1.md
```

## 4. Architecture rule

This project uses database-centric soft-DDD.

Canonical rule:

```text
docs/database-centric-soft-ddd-rule.md
```

Operational summary:

```text
schemas = domains / bounded contexts
tables = durable domain records
functions/RPCs = use cases / application actions
views/materialized views = read projections
policies = domain authorization rules
triggers/jobs = domain automations
api = public facade for PostgREST/client access
```

Do not model everything under `public`.
Do not expose raw domain tables to clients by default.
Do not bake project DDL into the reusable PG18 image.

## 5. Database image/stack vs DDL packages

Keep these layers separate:

```text
PG18 image/build recipe
  -> compiled database and extensions

Optional sibling stack services
  -> PostgREST, realtime bridge, HTML proof, future workers/gateways

Base DDL package
  -> reusable database-centric primitives

Project DDL packages
  -> Prop4You and later project schemas/RLS/RPCs/seeds
```

DDL root:

```text
database/ddl/
```

Base package:

```text
database/ddl/base/
```

Prop4You package:

```text
database/ddl/projects/prop4you/
```

The extraction of rules from Django apps must become framework-agnostic database-centric DDL. Do not create a `platform/django` package as the canonical target. Django, FastAPI, Kong, PostgREST or other gateways are consumers/transports, not owners of business truth.

## 6. Application Data Kernel context

Read:

```text
docs/pg18-application-data-kernel-context.md
```

The PG18 database is treated as an Application Data Kernel:

```text
transactional core
+ domain engine
+ event engine
+ JSONB contract engine
+ async operational engine
+ jobs/queue engine
+ integration/FDW hub
+ search/geo/AI extension surface
```

Important distinction:

```text
PG18 AIO = storage/read/maintenance I/O improvement.
Operational async = pgmq, pg_cron, pg_net, outbox, LISTEN/NOTIFY and external workers.
```

## 7. Prop4You context

Read:

```text
docs/prop4you-database-centric-base-extraction.md
docs/prop4you-core-db-to-ddl-analysis.md
```

Prop4You sources to analyze together:

- `app.prop4you.com` — older/base Django app surface.
- `prop4you-inertia` — evolved domain-oriented implementation.

Extract the best working rules from both, but convert them into framework-agnostic database-centric packages.

Canonical Prop4You truths:

```text
Lead Finder defines the canonical graph.
Matrix governs semantic meaning and mapping artifacts.
SourceHub owns ingress, lineage and canonical DTO publication.
Skip Trace enriches; it does not define owner/property truth.
Situations are structured facts, not tags.
Raw lineage, snapshots and operational truth remain distinct.
```

## 8. Realtime proof

Realtime v2 is local proof, not production claim.

Smoke command:

```bash
scripts/smoke-pg18-realtime-v2.sh --keep-stack
```

HTML proof when running:

```text
http://127.0.0.1:18083/
```

## 9. Safety and operational rules

- Do not print secrets.
- Do not assume prod/VPS without explicit scope.
- Do not create databases just to silence logs.
- Do not mutate Strapi or other services unless asked.
- Prefer scoped commits; never use broad `git add .` in dirty repos.
- Verify runtime claims with tools before reporting completion.
- If changing GitHub releases/tags/default branches, verify remotes and tag peeled commits.

## 10. OpenSpec execution

See the [agent delivery guide](docs/operations/agent-delivery.md) for queue and evidence operations.

Read the [execution protocol](openspec/README.md) and [evidence rules](openspec/coverage/progress.md). Reserve files before delegating. Use GPT-6.1 Terra high for implementation and GPT-6.2 Sol high for independent review in this wave. Give reviewers the diff, specification and evidence, without author reasoning. Record any unavailable model and leave review pending.

Update affected docs in the same PR. Revisit diagrams whenever decisions, states or dependencies change. Edit `docs/governance/authority.json` and the source pages, then run `python3 scripts/check-platform-docs.py --write` and `python3 scripts/check-platform-docs.py`. Preserve historical proof boundaries.


## Delivered DDL installer baseline

Before working on the DDL installer/base substrate, read:

```text
docs/ddl-installer-prd.md
docs/ddl-installer-tasks.md
```

Key current rules:

- Public references use prefix registry + uuid7 pointer semantics, not the old random 24-character suffix.
- Preserve the PG18 extension inventory; do not regress image extensions from DDL work.
- Base DDL now includes `database/ddl/base/0002_extensions.sql`; extension enablement is target-database DDL-owned and recorded in `base.extension_install_results`.
- DDL/script proofs require an isolated, pre-provisioned lab and a unique `LAB_ID`; reset and cleanup require explicit `--reset`. Follow [the DDL lab guard guide](docs/operations/ddl-lab-guard.md) before running `scripts/proof-ddl-base-lab.sh`.
- Multi-product cron policy: keep `cron.database_name=postgres`; product DBs such as `p4y` or lead-capture DBs use `cron.schedule_in_database(...)` from `postgres` and record `pg_cron` as `skipped_by_cron_database_name` locally.
- Database-centric methodology: every DDL/runtime/script/policy change must evolve the relevant documentation in the same work cycle. Update the nearest entrypoint (`AGENTS.md`, `README.md`, `llms.txt`, `llms-full.txt`), the canonical index, and task/proof docs when the change affects future operators.
- Database-centric app modeling is canonicalized in `docs/database-centric-app-model.md`: apps are DDL modules/schemas/tables/functions, not Django packages; BaseModel inheritance becomes explicit DDL contracts.
