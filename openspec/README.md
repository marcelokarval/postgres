# Plano PG18 Karval • execução por agentes

**Pré-requisito para iniciar qualquer frente** — execute a [Wave 0.1](coverage/README.md) e consulte a [matriz por regra](coverage/matrix.md). O estado ready do CLI indica que os artefatos existem. A execução depende também dos três checks, da revisão das regras e das dependências da tabela.

Base da auditoria [5984926d](https://github.com/marcelokarval/postgres/tree/5984926d77cfc89e5e6648cbd2b48ff94969b056) no develop. As propostas abaixo representam trabalho pendente. A RC1 tem evidência local. Não há aceite de produção. O plano cobre as seis frentes do diagnóstico de 19/12/2026. Os IDs de auditoria permanecem nas propostas.

## Ordem de integração

| Wave | Mudança e responsável | Depende do aceite de | Fonte |
|---|---|---|---|
| 0 | [add-platform-baseline](changes/add-platform-baseline/proposal.md) · Coordenação | - | AI-01 |
| 1 | [harden-pg18-distribution](changes/harden-pg18-distribution/proposal.md) · Infraestrutura | add-platform-baseline | DIST-01..07, DIST-09 |
| 1 | [make-ddl-installs-atomic](changes/make-ddl-installs-atomic/proposal.md) · Ferramentas SQL | add-platform-baseline | DDL-01, DIST-08 |
| 1 | [enforce-domain-invariants](changes/enforce-domain-invariants/proposal.md) · Banco de dados | add-platform-baseline | DDL-02, auditoria §3 |
| 2 | [add-fastapi-contracts](changes/add-fastapi-contracts/proposal.md) · API e contratos | make-ddl-installs-atomic, enforce-domain-invariants | API-01 |
| 3 | [deliver-durable-events](changes/deliver-durable-events/proposal.md) · Assíncrono | harden-pg18-distribution, add-fastapi-contracts | EVT-01..03, QUE-01..04, WF-01 |
| 4 | [add-pglite-agent-labs](changes/add-pglite-agent-labs/proposal.md) · DevEx e QA | make-ddl-installs-atomic, harden-pg18-distribution | DEV-01 |
| 5 | [verify-platform-readiness](changes/verify-platform-readiness/proposal.md) · Operações e QA | deliver-durable-events, add-pglite-agent-labs | DIST-10, AI-01, auditoria §8 |

## Como iniciar

Leia a entrada [AGENTS.md](../AGENTS.md) e o [índice canônico](../docs/canonical-docs-index.md). Use a CLI OpenSpec 2.4.1, com telemetria opcional desabilitada. Os comandos abaixo partem da raiz do clone.

```bash
export OPENSPEC_TELEMETRY=0
npx --yes @fission-ai/openspec@2.4.1 list
npx --yes @fission-ai/openspec@2.4.1 validate --all --strict --no-interactive
npx --yes @fission-ai/openspec@2.4.1 instructions apply --change add-platform-baseline
```

Primeira tarefa — [GOV-01, 1.1](changes/add-platform-baseline/tasks.md). Para cada mudança leia proposal, design, specs e tasks. Se já arquivada, consulte changes/archive e a capacidade em specs. As propostas introduzem os primeiros contratos OpenSpec deste repositório. Fazer merge das specs em openspec/specs via archive apenas depois do aceite da implementação. Registrar a data e atualizar os links deste índice ao arquivar.

## Paralelismo

A tabela define a ordem de integração. Após GOV-01, podem iniciar desenho dos contratos, fixtures, protótipo PGlite e desenho da entrega de eventos sem esperar todas as dependências de runtime. Após wave 0, abrir três worktrees para a wave 1. A equipe de invariantes reserva novos nomes, testa contra a base existente e coordena o manifesto com ferramentas SQL. A integração de contratos exige DDL e invariantes. O teste T2 da aplicação exige a imagem validada. A wave 4 independe dos workflows da wave 3. A wave 5 exige ambas. Não incluir uma mudança posterior no aceite de uma anterior.

Cada PR tem um responsável por mudança. Coordenação integra os arquivos de entrada e catálogo. Ferramentas SQL é responsável pelo formato do manifesto. Infraestrutura mantém o workflow de imagem. Cada outra frente adiciona workflow próprio quando necessário. Sincronizar antes de reservar migrations e registrar escopo no PR. Executar tarefas em ordem no grupo, marcando cada caixa apenas com evidência. Evitar edições concorrentes no mesmo tasks.md. Preservar os relatórios históricos e os experimentos de produto.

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
