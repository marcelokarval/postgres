# Plano PG18 Karval • execução por agentes

[Adendo Wave 0.3](../docs/wave-0-3.md) · [Autoridade documental](../docs/governance/index.md) · [Matriz atual](coverage/matrix.md)

**Pré-requisito para iniciar qualquer frente** — execute a [Wave 0.1](coverage/README.md) e consulte a [matriz por regra](coverage/matrix.md). O estado ready do CLI indica que os artefatos existem. A execução depende também dos checks de cobertura e progresso, da revisão das regras e das dependências da tabela.

Base da auditoria [5984926d](https://github.com/marcelokarval/postgres/tree/5984926d77cfc89e5e6648cbd2b48ff94969b056) no develop. As propostas abaixo representam trabalho pendente. A RC1 tem evidência local. Não há aceite de produção. O plano cobre as seis frentes do diagnóstico de 19/12/2026. Os IDs de auditoria permanecem nas propostas.

A proposta [optimize-agent-delivery](changes/optimize-agent-delivery/proposal.md) acompanha os controles de coordenação e evidência para entrega por agentes; seu estado e dependências constam na própria proposta.

## Ordem de integração

| Wave | Mudança e responsável | Depende do aceite de | Fonte |
|---|---|---|---|
| 0 | [add-platform-baseline](changes/add-platform-baseline/proposal.md) · Coordenação | - | AI-01 |
| 1 | [harden-pg18-distribution](changes/harden-pg18-distribution/proposal.md) · Infraestrutura | add-platform-baseline | DIST-01..07, DIST-09 |
| 1 | [make-ddl-installs-atomic](changes/make-ddl-installs-atomic/proposal.md) · Ferramentas SQL | add-platform-baseline | DDL-01, DIST-08 |
| 1 | [enforce-domain-invariants](changes/enforce-domain-invariants/proposal.md) · Banco de dados | add-platform-baseline | DDL-02, auditoria §3 |
| 1-lab | [add-pglite-agent-labs](changes/add-pglite-agent-labs/proposal.md) · laboratório rápido | GOV-01 (1.1–1.3) | DEV-01 |
| 2A | [add-fastapi-contracts](changes/add-fastapi-contracts/proposal.md) · contrato/mock/SDK | GOV-01 (1.1–1.3) | API-01 |
| 3 | [deliver-durable-events](changes/deliver-durable-events/proposal.md) · Assíncrono | harden-pg18-distribution, make-ddl-installs-atomic, enforce-domain-invariants, **marco 2A** | EVT-01..03, QUE-01..04, WF-01 |
| 2B | [add-fastapi-contracts](changes/add-fastapi-contracts/proposal.md) · aceite integrado | Wave 3, DDL, domínio e imagem | API-01 |
| 4 | [add-pglite-agent-labs](changes/add-pglite-agent-labs/proposal.md) · DevEx e QA | make-ddl-installs-atomic, harden-pg18-distribution | DEV-01 |
| 5 | [verify-platform-readiness](changes/verify-platform-readiness/proposal.md) · Operações e QA | deliver-durable-events, add-fastapi-contracts (2B), add-pglite-agent-labs | DIST-10, AI-01, auditoria §8 |

## Como iniciar

Leia a entrada [AGENTS.md](../AGENTS.md) e o [índice canônico](../docs/canonical-docs-index.md). Use a CLI OpenSpec 2.4.1, com telemetria opcional desabilitada. Os comandos abaixo partem da raiz do clone.

```bash
export OPENSPEC_TELEMETRY=0
npx --yes @fission-ai/openspec@2.4.1 list
npx --yes @fission-ai/openspec@2.4.1 validate --all --strict --no-interactive
npx --yes @fission-ai/openspec@2.4.1 instructions apply --change add-platform-baseline
```

Consulte o [progresso](coverage/progress.md) e selecione a primeira tarefa aberta elegível; o [registro da Wave 0](../docs/governance/encerramento-wave-0.md) apresenta resultados históricos e a sequência de revalidação; consulte o [registro de progresso](coverage/progress.json) para o estado atual de `add-platform-baseline/5.1`. Para cada mudança leia proposal, design, specs e tasks. Se já arquivada, consulte changes/archive e a capacidade em specs. As propostas introduzem os primeiros contratos OpenSpec deste repositório. Fazer merge das specs em openspec/specs via archive apenas depois do aceite da implementação. Registrar a data e atualizar os links deste índice ao arquivar.

## Paralelismo

A tabela define marcos e dependências, não exige arquivar uma mudança para iniciar suas atividades independentes. Após GOV-01 (tarefas 1.1–1.3 concluídas), iniciar 1-lab (init/seed/provas T1 elegíveis) e 2A sem aguardar GOV-02/03. A Wave 1 completa exige encerramento da Wave 0. Reservar nomes e coordenar manifestos com ferramentas SQL.

- Marco 2A: snapshot OpenAPI aprovado, mock isolado e três SDKs gerados, compilados e testados contra o mock. Registrar evidências T0 com SHA e abrir provas T2 pendentes. Não arquivar add-fastapi-contracts nesse marco.
- Wave 3: usa o contrato 2A e prova DDL, comando, outbox, PGMQ e workers por harness SQL/worker independente; não depende do aceite HTTP 2B. O 202 real é comprovado depois.
- Marco 2B: integrar FastAPI real com imagem/DDL/domínio e transporte da Wave 3, executar suíte de paridade e SDKs reais, validar 202 e SSE. Só então encerrar add-fastapi-contracts.
- Wave 4 conclui paridade PGlite frente ao digest real. Wave 5 exige Wave 3, 2B e 4. A entrega 1-lab não substitui o gate T2.

Cada PR tem um responsável por mudança. Coordenação integra os arquivos de entrada e catálogo. Ferramentas SQL é responsável pelo formato do manifesto. Infraestrutura mantém o workflow de imagem. Cada outra frente adiciona workflow próprio quando necessário. Sincronizar antes de reservar migrations e registrar escopo no PR. Executar tarefas conforme dependências do manifesto, respeitando a ordem dentro de cada marco, marcando cada caixa apenas com evidência. Evitar edições concorrentes no mesmo tasks.md. Preservar os relatórios históricos e os experimentos de produto.

## Regras de execução

- O contrato público é OpenAPI. A autoridade sobre transições e invariantes persistentes fica nos pacotes DDL. OpenSpec descreve o comportamento esperado. Não manter dois sistemas de migrations.
- Preservar IDs públicos, dados e checksums já aplicados. Versionar qualquer quebra de compatibilidade. A inicialização de tenants usa identidade validada e contexto por transação. Registrar auditoria de negócio sem expor payload bruto.
- T0 inclui contratos, fixtures e verificações estáticas. T1 cobre o subconjunto PGlite compatível. T2 exige PG18 Karval real em recurso descartável. Não apagar banco compartilhado, chamar providers reais, publicar imagem ou atuar em produção por causa deste plano.
- Para DDL existente, começar com `bash scripts/apply-ddl-package.sh --package database/ddl/base --dry-run`. O resultado prova ordem e hashes. É preciso executar SQL real em T2 para declarar comportamento. Validar também alterações que deixam o fluxo feliz inalterado.
- Um teste pode ficar BLOCKED com justificativa. Não marcar PASS nem arquivar a mudança sem as evidências obrigatórias. Documentar o comando reproduzível assim que criar cada nova suíte e ligar o resultado ao commit testado.

## Registro por mudança

Copiar [modelo de evidência](evidence-template.md) para docs/reports/platform/CHANGE-ID.md ao implementar. O autor entrega patch, testes e documentação. Revisão independente confere cada cenário contra o commit e registra decisão. Atualizar índice e validar todas as mudanças ao concluir. Sem aceite automático por contagem de arquivos ou tarefas.

## Instrução de partida para Codex e OpenCode

> Leia AGENTS.md, as fontes canônicas e openspec/README.md. Comece por add-platform-baseline ou pela mudança atribuída. Confira dependências e selecione a primeira tarefa aberta elegível. Identifique os arquivos sob sua responsabilidade e preserve alterações de outros agentes. Implemente o menor incremento verificável, rode os cenários correspondentes e registre evidência por ID. Atualize tasks.md e documentação no mesmo PR. Se faltar runtime, avance nas tarefas independentes e registre o bloqueio com precisão. Mantenha a proposta aberta até revisão e aceite.

## Wave 0.2

Antes de selecionar ou fechar tarefas, consultar [governança e evidências](coverage/progress.md) e executar `python3 scripts/check-progress.py --json`.
