# PG18 Database-Centric Platform — Canonical Docs Index

<!-- pg18:authority -->
[OpenSpec](../openspec/README.md) · [ADRs](governance/index.md) · [Wave 0.3](wave-0-3.md) · [Mocks](contracts/mock-existence.md) · [PGlite Karval](testing/capability-matrix.md)

RC1 local, base DDL e experimentos Prop4You têm aceites separados.
Consulte `python3 scripts/check-progress.py` antes de iniciar uma tarefa.

| Capacidade | Responsável | Estado | Evidência | SHA-256 da fonte (12) |
|---|---|---|---|---|
| [Plano de implementação OpenSpec](../openspec/README.md) | Coordenação | proposed | Pendente | `c520082246f3` |
| [Instância única e federação futura](governance/adrs/0001-instancia-federacao.md) | Coordenação | accepted | [Ver](../openspec/changes/add-platform-baseline/specs/platform-governance/spec.md) | `3be8d8453eb5` |
| [Autoridade SQL e contrato HTTP](governance/adrs/0002-autoridade-sql-http.md) | Coordenação | accepted | [Ver](../openspec/coverage/decisions.md) | `e3ced77f9eb7` |
| [Extensões e camadas DDL](governance/adrs/0003-extensoes-camadas.md) | Infraestrutura e Banco de dados | accepted | [Ver](../database/ddl/base/README.md) | `54f559e588a0` |
| [RC1 pura PostgreSQL 18](releases/18.0.0.001-karval-pure-rc1.md) | Infraestrutura | local-rc | [Ver](pg18-rc-publish-postgrest-rls-final-report.md) | `9acc025f0f90` |
| [Substrato DDL base reutilizável](../database/ddl/base/README.md) | Banco de dados | accepted | [Ver](reports/pg18-ddl-base-lab-proof.md) | `1fb6bc57ef3c` |
| [DDL Prop4You e provas experimentais](../database/ddl/projects/prop4you/README.md) | Banco de dados | experimental | [Ver](reports/prop4you-sourcehub-matrix-ddl-lab-proof.md) | `aec9179230dc` |
| [Contratos e integração FastAPI](../openspec/changes/add-fastapi-contracts/proposal.md) | API | proposed | Pendente | `5e3a04934130` |
| [Prova local PostgREST JWT e RLS](pg18-rc-publish-postgrest-rls-final-report.md) | API | experimental | [Ver](pg18-rc-publish-postgrest-rls-final-report.md) | `235b86053fe9` |
| [PGlite Karval](testing/capability-matrix.md) | DevEx e QA | proposed | Pendente | `246befa97549` |
| [Existência de dados e SDKs](contracts/mock-existence.md) | API | proposed | Pendente | `113630977459` |
| [Entrega coordenada por agentes](../openspec/changes/optimize-agent-delivery/proposal.md) | Coordenação | proposed | Pendente | `4e9d4d423459` |
| [Governança da plataforma](../openspec/changes/add-platform-baseline/proposal.md) | Coordenação | proposed | Pendente | `d83f1ff13a49` |
| [Laboratório T1 e paridade T2](../openspec/changes/add-pglite-agent-labs/proposal.md) | DevEx e QA | proposed | Pendente | `7ae39b6a9824` |
| [Distribuição PG18](../openspec/changes/harden-pg18-distribution/proposal.md) | Infraestrutura | proposed | Pendente | `06a1e0295b3b` |
| [Instalação atômica](../openspec/changes/make-ddl-installs-atomic/proposal.md) | Ferramentas SQL | proposed | Pendente | `2d91651f3e6a` |
| [Invariantes de domínio](../openspec/changes/enforce-domain-invariants/proposal.md) | Banco de dados | proposed | Pendente | `27c3713defc5` |
| [Eventos duráveis](../openspec/changes/deliver-durable-events/proposal.md) | Assíncrono | proposed | Pendente | `41ae31468734` |
| [Prontidão da plataforma](../openspec/changes/verify-platform-readiness/proposal.md) | Operações e QA | proposed | Pendente | `7379d6cc29ec` |
| [Guias de agentes](platform/agents/README.md) | DevEx e QA | proposed | Pendente | `a1ab4bd049b0` |
| [Inventário da plataforma](platform/inventory/README.md) | Infraestrutura | experimental | Pendente | `68b2c9277bca` |
| [Guia PGlite Karval](testing/karval-pglite.md) | DevEx e QA | proposed | Pendente | `a44d8c455d56` |
| [Guia de mock FastAPI](contracts/fastapi-mock.md) | API | proposed | Pendente | `127e6c9e831a` |
| [Guia SDK 2A](contracts/sdk-2a.md) | API | proposed | Pendente | `0d62ca68210c` |
| [Guia das próximas ondas](platform/next-waves.md) | Coordenação | proposed | Pendente | `8c6e3c836abb` |
| [Assets do laboratório Karval](testing/karval-assets.md) | DevEx e QA | proposed | Pendente | `c7fa2d5f1cd3` |
| [Governança de documentação](platform/governance-docs.md) | Coordenação | proposed | Pendente | `6f27e67eac01` |
| [Evidências de governança](platform/governance-proof.md) | Coordenação | proposed | Pendente | `ab6516799c53` |
| [Resultados da Wave 0](governance/encerramento-wave-0.md) | Coordenação | proposed | Pendente | `4a953d072520` |
| [Guia de ações PG18](governance/pg18-actions.md) | Infraestrutura | proposed | Pendente | `4b99f06eadc4` |
<!-- /pg18:authority -->

Status: ACTIVE_INDEX
Index review: 2026-12-20
Purpose: make the project knowledge map explicit for Thor/Hermes, humans and non-Hermes agents.

## 1. Start here

Read these first:

1. `AGENTS.md` — live agent entrypoint and operational guardrails.
2. `README.md` — human entrypoint and current status.
3. `llms.txt` — concise LLM/agent discovery context.
4. `llms-full.txt` — full LLM/agent context packet.
5. `docs/canonical-docs-index.md` — this documentation map.

## 2. Release identity

Current pure PG18 release:

- `docs/releases/18.0.0.001-karval-pure-rc1.md`
- GitHub release: `18.0.0.001-karval-pure-rc1`
- Registry digest: `sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f`

Meaning of pure:

- PG18 image/stack base only.
- No Prop4You/project DDL installed.
- No Strapi database.
- No production/VPS claim.

## 3. PG18 image/build/acceptance docs

Use these for image, extension, Nix, Docker, KVM and RC acceptance truth:

- [PG18 Nix source audit](pg18-nix-sources.md)
- `docs/pg18-full-parity-final-report.md`
- `docs/pg18-full-parity-acceptance.md`
- `docs/pg18-full-parity-prd.md`
- `docs/pg18-release-readiness-prd.md`
- `docs/pg18-release-readiness-final-report.md`
- `docs/pg18-rc-publish-postgrest-rls-final-report.md`
- `docs/pg18-rc-publish-postgrest-rls-task-reviews.md`

## 4. Realtime and PostgREST proof docs

Use these for database-centric API/realtime behavior:

- `docs/pg18-realtime-websocket-architecture.md`
- `docs/pg18-realtime-v2-llms-prd.md`
- `docs/pg18-realtime-v2-llms-tasks.md`
- `docs/pg18-realtime-v2-llms-task-reviews.md`
- `docs/pg18-realtime-v2-llms-final-report.md`
- `docs/pg18-realtime-v2-llms-browser-proof.html`

Runtime proof command:

```bash
scripts/smoke-pg18-realtime-v2.sh --keep-stack
```

HTML proof URL when running:

```text
http://127.0.0.1:18083/
```

## 5. Database-centric DDL and modeling docs

Use these for DDL package strategy, Application Data Kernel context, Prop4You extraction and soft-DDD rules:

- `docs/pg18-application-data-kernel-context.md`
- `docs/prop4you-database-centric-base-extraction.md`
- `docs/prop4you-core-db-to-ddl-analysis.md`
- `docs/pg18-database-centric-ddl-strategy.md`
- `docs/database-centric-soft-ddd-rule.md`
- `database/ddl/README.md`
- `database/ddl/base/README.md`
- `database/ddl/projects/prop4you/README.md`

Core rule:

```text
schemas = domains / bounded contexts
tables = durable domain records
functions/RPCs = use cases
views = projections
policies = authorization
triggers/jobs = automation
api = public facade
```

## 6. Runtime log / operational diagnosis docs

Use before acting on noisy local runtime logs:

- `docs/pg18-runtime-log-analysis.md`
- `docs/pg18-ddl-strategy-log-analysis-final-report.md`

Known diagnosis:

- `postgres@strapi` noise came from a Strapi Swarm service using ambiguous DB host `postgres` on a shared network.
- `supabase_admin` is an expected image/bootstrap/admin role, not a project app role or table.
- `safeupdate_probe` is a smoke table for preload hook validation; `UPDATE requires a WHERE clause` is expected pass behavior.

## 7. Release notes

- `docs/releases/18.0.0.001-karval-pure-rc1.md`

Future release notes should go under:

```text
docs/releases/<version>.md
```

## 8. Current implementation plan

Follow [OpenSpec](../openspec/README.md), the [Wave 0.3 addendum](wave-0-3.md) and the [execution manifest](../openspec/coverage/progress.md).

See the [agent delivery guide](operations/agent-delivery.md) for queue and evidence operations.

## 9. Agent rule

Hermes/Thor and other agents must not rely on memory alone. Before mutating this repository, read:

```text
AGENTS.md
README.md
llms.txt
llms-full.txt
docs/canonical-docs-index.md
```

Then read the domain-specific doc for the task.

## DDL installer baseline

- `docs/ddl-installer-prd.md` — active PRD for the DDL installer/base substrate slice.
- `docs/ddl-installer-tasks.md` — active task ledger for the DDL installer/base substrate slice.


## DDL installer delivered slice

- `docs/reports/base-ddl-deep-scan-and-pgaudit-notes.md` — follow-up rescan confirming public_id prefix registry, 16/16 base DDL scope check, full uuid7 public refs, and pgAudit comparison notes.
- `docs/ddl-installer-prd.md` — PRD for the executable base DDL installer slice.
- `docs/ddl-installer-tasks.md` — task ledger and execution evidence for the slice.
- `docs/reviews/ddl-installer-task-review.md` — task-by-task requested-vs-delivered review.
- `docs/reviews/ddl-installer-final-review.md` — final acceptance review.
- `docs/reviews/ddl-installer-architecture-rereview.md` — architecture PASS after implementation/fixes.
- `docs/proofs/ddl-installer-browser-proof.html` — local static browser-proof artifact.
- `docs/proofs/ddl-installer-browser-proof.md` — browser/console/vision QA notes.
- `docs/reports/ddl-installer-final-report.md` — final persisted closeout report.
## Portainer/pgAdmin parity for PG18

- `docs/pg18-portainer-pgadmin-prd.md` — PRD for local Portainer-managed postgres18 parity and pgAdmin access.
- `docs/pg18-portainer-pgadmin-tasks.md` — task ledger for the Portainer/pgAdmin parity slice.
- `docs/reports/pg18-postgres-stack-parity-review.md` — side-by-side postgres vs postgres18 stack comparison and risks.
- `docs/reports/pg18-portainer-pgadmin-final-report.md` — final runtime evidence and requested-vs-delivered report.
- `docker/postgres18.portainer.stack.yml` — secret-free canonical Portainer stack file for local postgres18.
## Provas DDL e de domínio

- [Provas DDL no CI PG18](operations/pg18-proof-ci.md)
- [Prova DDL em PG18](operations/ddl-pg18-proof.md)
- [Prova de planejamento DDL sem execução](operations/ddl-dryrun-proof.md)
- [Prova de invariantes de domínio](operations/domain17.md)

## DDL base live lab proof

- `scripts/proof-ddl-base-lab.sh` — guarded lab proof: extensions, DDL base apply/reapply and functional tests.
- [DDL lab guard guide](operations/ddl-lab-guard.md) — isolated lab pre-provisioning, unique `LAB_ID`, and explicit `--reset` requirements.
- `docs/reports/pg18-ddl-base-lab-proof.md` — historical evidence for `pg18_ddl_lab` on local postgres18 Swarm; it predates the current guarded lab procedure.
- `docs/pg18-multidb-cron-policy.md` — active pg_cron policy: `postgres` as central scheduler with `cron.schedule_in_database(...)` for product DBs.
- `README.md`, `AGENTS.md`, `llms.txt`, `llms-full.txt` — database-centric documentation discipline: implementation changes must update relevant docs in the same cycle.
- `docs/database-centric-app-model.md` — canonical methodology for database-centric apps/modules, Django BaseModel-to-DDL contract translation, Prop4You examples, and app completion checklist.
- `docs/reports/prop4you-inertia-app-inventory-and-extraction-order.md` — static inventory of Prop4You Inertia backend apps/models/dependencies and recommended database-centric business-rule extraction order.
- `docs/issues/00-prop4you-database-centric-extraction-plan/` — PRD/task/review/browser-proof stack for Prop4You database-centric extraction, JSONB provider payload strategy, Matrix/SourceHub/LeadFinder dictionary plan, and DDL comment standards.
- `docs/issues/01-prop4you-provider-payload-corpus/` — provider payload corpus PRD/tasks/review stack for REIQ, DirectSkip, Realtor.com and internal payload side-by-side comparison before Prop4You DDL freeze.
- `docs/issues/02-prop4you-sourcehub-matrix-ddl/` — PRD/tasks/review stack for first experimental Prop4You provider registry, SourceHub corpus/enrichment queue, Matrix semantic dictionary DDL and lab proof.
- `docs/reports/prop4you-sourcehub-matrix-ddl-lab-proof.md` — lab proof applying base + Prop4You provider/sourcehub/matrix experimental DDL in a clean PG18 lab DB.
- `docs/issues/03-prop4you-leadfinder-canonical-cycle-analysis/` — analysis correcting Matrix/SourceHub/LeadFinder ownership: LeadFinder generates canonical dictionary; Matrix produces transformation artifacts; SourceHub translates raw into LeadFinder-consumable DTOs.
- `docs/issues/04-prop4you-leadfinder-dictionary-from-raws/` — PRD/tasks/review stack implementing LeadFinder-owned canonical dictionary v0 born from raw/code/baseline evidence and reclassifying Matrix canonical tables as mirror/candidate review.
- `database/ddl/projects/prop4you/leadfinder/0001_canonical_dictionary.sql` — experimental LeadFinder dictionary v0 with 15 family candidates and 36 field candidates.
- `docs/issues/05-prop4you-matrix-artifacts-reiq-raws/` — PRD/tasks/review stack for Matrix mapping sessions/transformation artifacts and REIQ raw JSONB lab ingestion proof.
- `database/ddl/projects/prop4you/matrix/0002_mapping_sessions.sql` — experimental Matrix artifact gate linking mapping sessions/artifacts/field mappings to LeadFinder dictionary versions.
- `scripts/ingest-prop4you-reiq-raws-lab.py` — lab-only REIQ raw JSONB ingestion script; dry-run by default and no payload values printed.
- `docs/issues/06-prop4you-raw-extractors-leadfinder-modeling/` — PRD/tasks/review stack for SQL/Python raw path extractors feeding LeadFinder Group modeling evidence.
- `database/ddl/projects/prop4you/matrix/0003_raw_path_extractors.sql` — experimental Matrix SQL extractor gate for SourceHub raw_records JSONB path/type/count evidence.
- `scripts/extract-prop4you-reiq-path-candidates.py` — safe local Python scanner for REIQ path/type/frequency summaries without raw values.
- `docs/issues/07-prop4you-leadfinder-gap-bridge-quality-report/` — PRD/tasks/review stack for LeadFinder raw evidence gap bridge and separate Matrix quality report.
- `database/ddl/projects/prop4you/leadfinder/0002_raw_evidence_gap_bridge.sql` — LeadFinder-owned bridge from raw path evidence to canonical gaps/growth pressure signals.
- `database/ddl/projects/prop4you/matrix/0004_quality_report_artifacts.sql` — separate Matrix quality_report artifact helper over raw path extraction evidence.
- `docs/issues/08-prop4you-matrix-field-mapping-prepare-promotions/` — PRD/tasks/review stack for gateway-agnostic Matrix field_mapping_set and LeadFinder prepare-only promotions.
- `database/ddl/projects/prop4you/matrix/0005_field_mapping_set_artifacts.sql` — Matrix field_mapping_set artifacts generated from LeadFinder bridge rows.
- `database/ddl/projects/prop4you/leadfinder/0003_prepare_dictionary_promotions.sql` — LeadFinder prepare-only dictionary promotion proposals from Matrix field_mapping_set artifacts.
- `docs/issues/09-prop4you-sourcehub-translated-dto-publications/` — PRD/tasks/review stack for T4 SourceHub translated DTO publications.
- `database/ddl/projects/prop4you/sourcehub/0002_translated_dto_publications.sql` — SourceHub T4 translated DTO publication table, validation trigger, review view, and publication function.
- `docs/issues/10-prop4you-lfg-staging-materialization-operational/` — PRD/tasks/review stack for T5 LFG staging/materialization/operational minimum.
- `database/ddl/projects/prop4you/leadfinder_group/` — LeadFinder Group T5 staging candidates, materialization runs/results, and minimal operational groups/events/facets.
- `docs/issues/11-prop4you-system-schema-lfg-topology/` — system/LFG vs user workspace boundary, multi-Postgres/FDW topology, and marker/tag semantic split.
- `docs/issues/12-prop4you-lfg-feedback-promotion-policy/11-feedback-promotion-architecture.md` — LFG feedback votes, marker review/apply, and dictionary promotion apply policy.
- `docs/issues/13-prop4you-lfg-system-ddl-json-readiness/11-system-ddl-json-readiness-matrix.md` — LFG readiness audit comparing legacy system, PG18 DDL, and REIQ JSON path evidence.
- `docs/issues/14-prop4you-json-curation-pg18-jsonb-strategy/12-adr-pg18-jsonb-first-canonical-modeling.md` — ADR for JSONB-first/JSONSchema-governed LFG modeling before table expansion.
- `docs/schemas/prop4you/lfg/` — machine-readable LFG canonical JSONSchema envelopes and projection policy.
- `database/ddl/projects/prop4you/leadfinder_group/0005_canonical_jsonschema_registry.sql` — queryable PG18 registry for LFG JSONSchema envelopes and JSONB-to-relational projection gates.
- `docs/reports/prop4you-lfg-jsonschema-registry-proof.md` — proof that JSONSchema artifacts and PG18 registry apply/query assertions pass.
- `docs/corpus/prop4you/lfg/prop4you-inertia-json-manifest.v1.jsonl` — full redacted manifest of every `.json` under `prop4you-inertia` with path/hash/type/classification.
- `docs/corpus/prop4you/lfg/prop4you-inertia-lfg-corpus-base.v1.jsonl` — enriched LFG corpus base decisions from prop4you-inertia JSONs.
- `docs/issues/16-prop4you-inertia-json-corpus-lfg-manifest/` — Slice 16 PRD/tasks/reviews/browser/final report for using prop4you-inertia JSONs as governed LFG corpus base.
- `database/ddl/projects/prop4you/leadfinder_group/0006_projection_candidate_review_board.sql` — LFG review-board DDL for JSON path projection candidates, semantic lanes, seven-gate evaluations, and explicit decisions.
- `docs/issues/17-prop4you-lfg-projection-candidate-review-board-ddl/` — Slice 17 PRD/tasks/reviews/browser/final report for projection candidate review board DDL.
- `docs/reports/prop4you-lfg-projection-candidate-board-proof.md` — PG18 lab proof for the LFG projection candidate review board.

- `database/ddl/projects/prop4you/leadfinder_group/0007_systemarea_autocomplete_geography_projection.sql` — real SystemArea/autocomplete geography projection for LFG location filtering.
- `docs/reports/prop4you-lfg-systemarea-autocomplete-geography-proof.md` — PG18 proof for SystemArea autocomplete geography projection.

- [Reuso Nix no CI PG18](operations/nix-reuse.md)
- [Runner PG18](operations/runner18.md)
- [Domínio PG18](operations/domain18.md)
- [Adaptador PG18](operations/adapter18.md)
- [Eventos PG18](operations/events18.md)

- [Decodificação lógica wal2json em PG18](operations/wal2json.md)
- [Candidato de minimização de auditoria](operations/audit19.md)

- [Preparação de evidência runtime PG18](operations/runtime20.md)
- [Elegibilidade de retenção da auditoria](operations/domain20.md)
- [Falha intermediária e retomada DDL](operations/atomic20.md)

- [Preflight do harness PG18](operations/pg18-harness.md)
- [Executor T2 PG18](operations/t2-executor.md)
