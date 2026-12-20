# Wave 0.1 • Cobertura anterior à implementação

[Wave 0.3 e escopo atual](../../docs/wave-0-3.md) · As contagens da Wave 0.1 abaixo são históricas. O catálogo ativo é scope.json e a versão anterior está em scope-v2.json.

[Ver matriz](matrix.md) · [Catálogo fechado](scope.json) · [Ordem de integração](../README.md) · [Decisões aprovadas](decisions.md) · [Segunda homologação](semantic-homologation.md) · [Registro por regra](semantic-review.json)

A revisão de 19/12/2026 decompõe o plano 1ade0fe em regras verificáveis; após ratificação D01–D18, conserva 110 regras e acrescenta 46, totalizando 156. A Wave 0.1 é uma etapa documental transversal às oito mudanças, antes de iniciar GOV-01. As caixas da seção Wave 0.1 em cada tasks.md são provas a realizar durante a implementação da frente correspondente. A numeração do grupo Encerramento avançou uma posição. A identidade estável é o ID da regra, com escopo da mudança para tarefas numeradas.

## Gate de início

Na raiz do clone execute os comandos abaixo. A [Wave 0.2](progress.md) acrescenta o controle de evidências e a classificação dos workflows. Exija sucesso de todos no mesmo SHA antes de iniciar a implementação. O workflow OpenSpec coverage repete a verificação. Tornar um check obrigatório para merge depende das regras do GitHub. Este plano não altera proteção de branch.

```bash
python3 scripts/check-spec-coverage.py
python3 scripts/test-spec-coverage.py
python3 scripts/test-progress.py
python3 scripts/check-progress.py --json
python3 scripts/check-workflows.py  # PyYAML 6.0.3
python3 scripts/test-workflows.py
OPENSPEC_TELEMETRY=0 npx --yes @fission-ai/openspec@2.4.1 validate --all --strict --no-interactive
```

O escopo foi fechado a partir dos achados identificados na auditoria do commit 5984926d e dos 24 requisitos gerais do plano. Uma regra coberta tem origem, requisito geral, texto normativo, condição e resultado de aceite e exceção, tarefa exclusiva, nível e dois identificadores de teste previstos. Fórmula = regras completas / regras congeladas. Uma lacuna invalida o gate. A métrica de rastreabilidade não atesta execução de testes, qualidade de produto ou ausência de futuras regras. O registro semântico vincula decisões ratificadas e hash do conteúdo revisado, sem afirmar aprovação independente. As 18 decisões de arquitetura foram ratificadas pelo owner; a revisão textual desta rodada é autoral e deve ser revisada pelo fluxo normal do PR. Não projetar esta métrica sobre todas as regras de negócio futuras da Prop4You.

## Fontes e limites

| Frente | Origem da auditoria | Referências de decisão |
|---|---|---|
| Distribuição | DIST-01 minor, 02 memória, 03 digest, 04 artefatos, 05 fontes, 06 logs, 07 CI, 08 laboratório, 09 omissões, 10 recuperação e operação | nix/config.nix, Dockerfile-18, docker/postgres18.portainer.stack.yml, scripts/validate-pg18.sh, scripts/proof-ddl-base-lab.sh |
| Banco | DDL-01 instalação, DDL-02 domínio e contratos SQL | scripts/apply-ddl-package.sh, database/ddl/base, database/ddl/projects/prop4you, docs/schemas/prop4you/lfg |
| Eventos | EVT-01 cursor, 02 conexão, 03 entregas, QUE-01 publicação, 02 workers, 03 intenção, 04 cron, WF-01 integração | base/0009, SourceHub, laboratório docker/pg18-postgrest-rls, política de cron |
| HTTP | API-01 FastAPI, modelos públicos, mocks e SDKs | base/0010 e proposta add-fastapi-contracts |
| Desenvolvimento | DEV-01 isolamento e paridade | proposta add-pglite-agent-labs, imagem Karval como T2 |
| Agentes | AI-01 governança e provas | AGENTS.md, índice canônico e roteiro de execução |

T0 cobre checks estáticos e mocks. T1 usa PGlite descartável. T2 exige digest PG18 real. A coluna nível indica a primeira prova planejada. Integrações com banco, callbacks, workers, autenticação e SDKs reais também exigem T2 mesmo quando há T0. Usar o modelo de evidência para registrar ambos os IDs com comando, commit, resultado, ambiente, teste real e parecer do revisor. Uma tarefa aberta só pode ser marcada após a prova correspondente.

## Política de alteração

Cada entrada de scope.json relaciona ID a [origem, pai, nível, mudança, capacidade, tarefa]. O catálogo é independente da geração da matriz. Para alterar o denominador, apresentar diff de IDs, justificativa e revisão de escopo. Preservar scope-v1.json e mappings originais, atualizar catálogo e PIN SHA-256 mediante diff e revisão do owner; não reduzir escopo unilateralmente. Atualizar semantic-review.json somente após revisão do conteúdo alterado e gerar matriz com python3 scripts/check-spec-coverage.py --write. O verificador também verifica decisões, hash dos blocos e marcos de tarefas. Revisão independente não é substituída por hash. Mudanças no texto de um cenário exigem revisão semântica mesmo com o mesmo ID. Para uma nova frente ou mudança fora da baseline, ampliar o catálogo explicitamente. Ao arquivar, conservar o delta em changes/archive e gerar a matriz outra vez.

## Definições ratificadas e parâmetros futuros

Consultar [decisions.md](decisions.md) e [semantic-homologation.md](semantic-homologation.md). Os 18 grupos foram ratificados. A revisão documental cobre 156 regras e 24 requisitos gerais, com 312 cenários específicos mais 48 gerais. Cada regra tem fase, decisões e hash de revisão. O estado funcional segue PENDING; não marcar caixas até evidências. Para valores de perfil e políticas específicas por entidade, seguir responsáveis e gates descritos no relatório. Nenhuma topologia nova ou deploy foi autorizado.
