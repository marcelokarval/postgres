# Registro de encerramento da Wave 0

<!-- impact: governance infra -->

Consulte o [registro de progresso](../../openspec/coverage/progress.json) para o estado atual de `add-platform-baseline/5.1`, os pareceres e as revalidações. Este documento reúne uma fotografia histórica até o PR #7, sem promover testes anteriores a prova do conteúdo atual. Escopo: [add-platform-baseline](../../openspec/changes/add-platform-baseline/proposal.md), seus três requisitos e 15 regras T0 da [spec](../../openspec/changes/add-platform-baseline/specs/platform-governance/spec.md). Consulte o registro para comandos, ambiente, artefatos, hashes, revisores e SHA completos.

## Resultados por requisito

| Requisito | Resultado registrado em T0 | Revisão testada |
|---|---|---|
| 1.3 | GOV-01-OK: PASS — Cinco entradas sincronizadas, 18 capacidades e 13 páginas verificadas; GOV-01-EX: PASS — Casos negativos rejeitados com caminho ou campo, oito testes passaram | `50e99d34cdb3` |
| 2.3 | GOV-02-OK: PASS — Categorias distintas verificadas com runner sintético; sem runner permanecem vazias e BLOCKED; GOV-02-EX: PASS — Sem runner, inventário retornou BLOCKED com motivo e prova permanece aberta; categorias atuais vazias. | `882d61db950f` |
| 3.3 | GOV-03-OK: PASS — Verificações de navegação e conteúdo passaram no clone limpo; GOV-03-EX: PASS — Fixture negativa rejeitada; verificações de colisão e reservas passaram. | `882d61db950f` |

GOV-02 usou runner sintético: o cenário de ausência de runner passou por registrar BLOCKED; isso não prova extensões ou funções em uma imagem atual. Os 30 DDL classificados e a evidência da RC1 são históricos e limitados ao ambiente indicado.

## Resultados por regra

A tabela é uma fotografia do PR #7 no SHA `e353a9a6170b`, com resultados registrados para cada cenário de aceite (OK) e exceção (EX), todos T0. As revalidações atuais constam do [progresso](../../openspec/coverage/progress.json); alterações posteriores exigem revalidar os cenários afetados.

| Regra | Tarefa | OK | EX | SHA testado |
|---|---|---|---|---|
| BR-MAP | 4.1 | PASS | PASS | `e353a9a6170b` |
| BR-ADR | 4.2 | PASS | PASS | `e353a9a6170b` |
| BR-BASELINE | 4.3 | PASS | PASS | `e353a9a6170b` |
| BR-TRACE | 4.4 | PASS | PASS | `e353a9a6170b` |
| BR-READY | 4.5 | PASS | PASS | `e353a9a6170b` |
| BR-GUIDE | 4.6 | PASS | PASS | `e353a9a6170b` |
| BR-DONE | 4.7 | PASS | PASS | `e353a9a6170b` |
| BR-NAMING | 4.8 | PASS | PASS | `e353a9a6170b` |
| BR-REVIEW | 4.9 | PASS | PASS | `e353a9a6170b` |
| BR-SEMANTIC | 4.10 | PASS | PASS | `e353a9a6170b` |
| BR-SCOPECHANGE | 4.11 | PASS | PASS | `e353a9a6170b` |
| BR-EVIDENCE | 4.12 | PASS | PASS | `e353a9a6170b` |
| BR-DOCSYNC | 4.13 | PASS | PASS | `e353a9a6170b` |
| BR-AGENTROLE | 4.14 | PASS | PASS | `e353a9a6170b` |
| BR-AGENTPROOF | 4.15 | PASS | PASS | `e353a9a6170b` |

Os resultados de BR-MAP e BR-DOCSYNC na tabela antecedem alterações posteriores nas fontes e no catálogo. Consulte o [progresso](../../openspec/coverage/progress.json) para as revalidações; revisões históricas não aprovam automaticamente alterações relevantes posteriores.

## Limites e sequência de revalidação

A RC1 é local, o DDL base é separado e Prop4You permanece experimental. Nenhuma destas provas estabelece aceite de produção, execução T2 atual ou paridade PGlite. Consulte o [inventário](../platform/inventory/README.md) e a [matriz de capacidades](../testing/capability-matrix.md).

Ao alterar fontes ou preparar o aceite, siga a sequência e consulte o progresso para os resultados já registrados:

1. Integrar o [guia de ações PG18](pg18-actions.md) e as fontes aplicáveis; regenerar os cinco pontos com `python3 scripts/check-platform-docs.py --write` e validar com `python3 scripts/check-platform-docs.py`.
2. Reexecutar BR-MAP e BR-DOCSYNC e demais provas afetadas; registrar SHA, comando, ambiente, resultado e artefato conforme [evidências](../../openspec/coverage/progress.md). Validar a spec com `OPENSPEC_TELEMETRY=0 npx --yes @fission-ai/openspec@2.4.1 validate add-platform-baseline --strict --no-interactive` sobre a revisão final.
3. Submeter o diff e as provas a revisões técnica e semântica independentes na mesma revisão. Corrigir divergências e repetir provas e pareceres afetados; só registrar 5.1 como concluída após evidências e aceite. Archive depende do aceite integral da mudança.
4. Prosseguir conforme dependências do [plano](../../openspec/README.md) e [próximas ondas](../platform/next-waves.md), mantendo marcos 1-lab e 2A distintos dos gates T2 e 2B.

A validação estrita OpenSpec executada durante a elaboração deste registro retornou `Change 'add-platform-baseline' is valid`. O resultado da revisão integrada e suas revalidações devem ser consultados no [progresso](../../openspec/coverage/progress.json).
