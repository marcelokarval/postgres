# Inventário GOV-02

<!-- impact: governance -->

O inventário é um retrato reproduzível de fontes e, opcionalmente, observações de um runner confiável. Não instala DDL, não conecta a bancos e não executa provas por conta própria. A maturidade classifica o **pacote**, não certifica cada arquivo ou sua instalação. Os 30 arquivos abaixo são a base original presente neste checkout; novos SQLs são incluídos automaticamente e pacotes desconhecidos recebem `unclassified`.

## Geração e testes

A partir da raiz do repositório:

```bash
python3 scripts/platform-inventory.py > /tmp/inventory-1.json
python3 scripts/platform-inventory.py > /tmp/inventory-2.json
cmp /tmp/inventory-1.json /tmp/inventory-2.json
python3 scripts/test-platform-inventory.py
```

O resultado inclui o commit obtido de `git rev-parse HEAD`, mas os arquivos DDL são lidos da árvore de trabalho e têm hashes próprios: alterações não commitadas podem diferir do commit. Para reprodutibilidade, use a mesma árvore, commit e dados do runner. Não há dependência de um SHA específico. O relatório não contém data, caminhos absolutos ou saída bruta de comandos. Sem runner, `current.status` é `BLOCKED`, com motivo, e a prova permanece aberta.

## Contrato opcional de runner

`python3 scripts/platform-inventory.py --runner /caminho/executavel` executa um programa **confiável**, sem argumentos, que retorna somente um JSON no stdout. Ele deve medir o ambiente apropriado e emitir apenas identificadores sanitizados, nunca credenciais, URLs com credenciais, dados de clientes ou payloads. O próprio runner é responsável por não enviar informações sensíveis: validação de sintaxe não detecta todos os segredos. Exemplo sintético (valores ilustrativos, não evidência):

```json
{"commit":"<git rev-parse HEAD>","digest":"sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f","postgres_version":"18.0","binaries":["postgres"],"installed_extensions":["pgcrypto"],"preload":["pgaudit"],"exercised_functions":["base.example"]}
```

Todas as chaves são obrigatórias, sem chaves extras; as quatro categorias são listas de identificadores distintos. Commit e digest devem coincidir com o HEAD e o digest histórico da RC. Cada identificador e versão aceita apenas letras ASCII, dígitos e `_.+:/@-`, até 96 caracteres. Listas vazias são válidas e não provam ausência. Runner inexistente, falho, expirado, JSON inválido ou identidade divergente resulta em `BLOCKED`; saída e erros do runner não são reproduzidos. Dados aceitos são `OBSERVED`, uma declaração do runner, não `PASS`: identidade declarada não é atestação independente, e a ferramenta não verifica os testes, ambiente ou imagem. A revisão e prova T2 continuam abertas. Use runner isolado e auditado; executar um programa arbitrário implica confiar nele.

## Fontes e limites históricos

- [Release RC1](../../releases/18.0.0.001-karval-pure-rc1.md): digest de registro, lista de preload e fronteira de release pura, sem DDL de projeto. [Relatório de publicação](../../pg18-rc-publish-postgrest-rls-final-report.md) registra PostgreSQL 18.0, validação binária `psql_18_bin` e `psql_18_slim_bin`, e provas RPC/RLS e realtime locais. A identidade de commit da imagem histórica não está estabelecida por este inventário.
- [Paridade histórica](../../pg18-full-parity-final-report.md) lista extensões testadas e bibliotecas presentes, inclusive limites de `supautils` e `plan_filter`; seu image ID local é diferente do digest de registro da RC. Isso não prova que aquelas extensões estejam criadas no banco atual.
- [Lab DDL base](../../reports/pg18-ddl-base-lab-proof.md) registra instalações por banco e comportamentos exercitados em `pg18_ddl_lab`, inclusive `pg_cron` ignorado pela configuração. É um laboratório posterior, não conteúdo da imagem pura nem prova atual.

As categorias do JSON atual são independentes: `binaries` (binários observados), `installed_extensions` (extensões criadas no banco observado), `preload` (bibliotecas configuradas) e `exercised_functions` (funções efetivamente chamadas pelo runner). A lista histórica de preload não preenche essas categorias atuais. A mera presença de binário não demonstra criação de extensão ou funcionamento; nenhum resultado histórico é transferido para outra imagem por nome ou versão.

## Classificação dos 30 DDL originais

A base é `accepted` como substrato; Prop4You é `experimental`, embora alguns READMEs de subpacotes descrevam estágios de trabalho diferentes. A lista não representa ordem global de instalação.

| Arquivo relativo a `database/ddl/` | Pacote | Maturidade |
|---|---|---|
| `base/0001_install_tracking.sql` | `base` | accepted |
| `base/0002_extensions.sql` | `base` | accepted |
| `base/0003_base_schemas_roles_context.sql` | `base` | accepted |
| `base/0004_public_id.sql` | `base` | accepted |
| `base/0005_lifecycle_columns_triggers.sql` | `base` | accepted |
| `base/0006_jsonb_contract_helpers.sql` | `base` | accepted |
| `base/0007_search_normalization.sql` | `base` | accepted |
| `base/0008_audit_log.sql` | `base` | accepted |
| `base/0009_realtime_base.sql` | `base` | accepted |
| `base/0010_api_base.sql` | `base` | accepted |
| `projects/prop4you/0001_schemas.sql` | `projects/prop4you` | experimental |
| `projects/prop4you/leadfinder/0001_canonical_dictionary.sql` | `projects/prop4you/leadfinder` | experimental |
| `projects/prop4you/leadfinder/0002_raw_evidence_gap_bridge.sql` | `projects/prop4you/leadfinder` | experimental |
| `projects/prop4you/leadfinder/0003_prepare_dictionary_promotions.sql` | `projects/prop4you/leadfinder` | experimental |
| `projects/prop4you/leadfinder/0004_dictionary_promotion_review_apply.sql` | `projects/prop4you/leadfinder` | experimental |
| `projects/prop4you/leadfinder_group/0001_staging_candidates.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0002_materialization_runs.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0003_operational_minimum.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0004_user_feedback_markers.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0005_canonical_jsonschema_registry.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0006_projection_candidate_review_board.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/leadfinder_group/0007_systemarea_autocomplete_geography_projection.sql` | `projects/prop4you/leadfinder_group` | experimental |
| `projects/prop4you/matrix/0001_semantic_dictionary.sql` | `projects/prop4you/matrix` | experimental |
| `projects/prop4you/matrix/0002_mapping_sessions.sql` | `projects/prop4you/matrix` | experimental |
| `projects/prop4you/matrix/0003_raw_path_extractors.sql` | `projects/prop4you/matrix` | experimental |
| `projects/prop4you/matrix/0004_quality_report_artifacts.sql` | `projects/prop4you/matrix` | experimental |
| `projects/prop4you/matrix/0005_field_mapping_set_artifacts.sql` | `projects/prop4you/matrix` | experimental |
| `projects/prop4you/providers/0001_provider_registry.sql` | `projects/prop4you/providers` | experimental |
| `projects/prop4you/sourcehub/0001_sourcehub_corpus.sql` | `projects/prop4you/sourcehub` | experimental |
| `projects/prop4you/sourcehub/0002_translated_dto_publications.sql` | `projects/prop4you/sourcehub` | experimental |
