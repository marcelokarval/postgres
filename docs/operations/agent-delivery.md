# Wave 0.4: operação de entrega por agentes

<!-- impact: governance infra -->

Esta change é proposta adicional às 254 tarefas do [plano](../../openspec/README.md); não altera seus gates. Consulte [progresso](../../openspec/coverage/progress.md), [spec](../../openspec/changes/optimize-agent-delivery/specs/agent-delivery/spec.md) e [tarefas](../../openspec/changes/optimize-agent-delivery/tasks.md). As ferramentas abaixo só devem ser usadas depois de integradas e validadas. A fila coordena trabalho; o registro de progresso e as provas continuam sendo a autoridade para aceite.

```mermaid
flowchart TD
    A[Consultar progresso e dependências] --> B[Reservar tarefa e caminhos]
    B --> C[Implementar em worktree isolada]
    C --> D[Preparar resultados e revisão]
    D --> E{Runtime e revisores disponíveis?}
    E -->|Não| F[Registrar bloqueio e manter pendência]
    E -->|Sim| G[Revisar diff e provas]
    G --> H{Mudança aceita?}
    H -->|Não| C
    H -->|Sim| I[Integrar e revalidar impactos]
```

## Operação

1. Execute `python3 scripts/check-progress.py --json` com histórico Git completo; avalie dependências e selecione tarefa elegível. Erro de commit ausente é bloqueio, não autorização para ignorar o verificador. Leia proposal, design, spec e tasks. Considere o estado de cada tarefa, não apenas a quantidade de caixas.
2. Coordene uma worktree e branch por pacote, por exemplo `git worktree add -b agent/<pacote> ../agent-<pacote> develop`. Registre base, dono, tarefa e caminhos exclusivos. Não use a mesma branch em worktrees simultâneas. Cada clone independente precisa de coordenação externa: arquivo local compartilhado não é lock distribuído.
3. Consulte e reserve pela CLI de fila. Revise conflitos inclusive diretórios ancestrais, tarefas e arquivos comuns. Uma única pessoa integra catálogo, manifesto, `progress.json` e cada `tasks.md`; agentes entregam patches separados. Não sobrescreva alterações alheias. Se a reserva ficar órfã, confirme titular, estado e artefatos antes da liberação coordenada.
4. Faça incrementos pequenos e teste cenário feliz e exceção, com dados sintéticos. Quando houver T2, use imagem por digest e laboratório isolado; ausência de runtime mantém a tarefa bloqueada. Prepare resultado com comando, ambiente, caso, nível, esperado, observado, status e artefato sanitizado, incluindo digest da imagem em T2. Hash não comprova que o comando foi executado.
5. Encaminhe diff, spec e evidência a revisores técnico e semântico independentes do autor, na mesma revisão, sem raciocínio do autor. Registre modelos indisponíveis e parecer pendente. Mudança relevante após parecer requer reavaliar dependentes, testes e pareceres afetados. Integre sequencialmente e execute checks no resultado integrado antes de registrar aceite.

## Entrega após o PR #17

O [PR #17](https://github.com/marcelokarval/postgres/pull/17) teve os quatro workflows concluídos com sucesso para o head `128bb9e5ed6f353909a781d6f8ec5ae8bf42b499` e foi integrado a `develop` pelo merge `c3abd440c4b1e6434acb8f1493a7786bae424467`. O aceite operacional foi do solicitante, sem review formal no GitHub. Esse registro é histórico e não comprova a CI ou a prova T2 de uma revisão posterior. Para execução PG18, consulte [ações e diagnóstico](../governance/pg18-actions.md) e [reuso Nix](nix-reuse.md).

Divida a mudança OpenSpec em contratos e incrementos verificáveis. Antes de delegar, combine tarefa, base, dono, caminhos, interfaces, dependências e evidências esperadas. Reserve por worktree conforme a CLI abaixo. Trabalhos sem conflito podem seguir em paralelo com GPT-6.1 Terra high. Encaminhe cada incremento com o mesmo diff, contrato e evidências para dois revisores independentes GPT-6.2 Sol high, um técnico e outro semântico, sem o raciocínio do autor. Registre os pareceres e o SHA revisado. Se o modelo ou uma revisão não estiver disponível, registre a pendência. Esses pareceres não são aprovação do GitHub e não substituem as proteções da branch. Alterações posteriores exigem avaliar e repetir os testes e pareceres afetados.

```mermaid
flowchart TD
    A[OpenSpec e contratos] --> B[Reservar worktrees]
    B --> C[Implementar em paralelo]
    C --> D[Validar e registrar evidências]
    D --> E[Revisões técnica e semântica]
    E --> F{Alteração ou falha?}
    F -->|Sim| C
    F -->|Não| G[PR curto para develop]
    G --> H[Conferir CI e integrar]
    H --> I[Revalidar no resultado integrado]
```

Revise registros T0 quando fontes, documentação, índices ou seus contratos mudarem. Compare o escopo do commit testado e os arquivos atuais, confira os hashes dos artefatos registrados e o fingerprint do manifesto, e determine quais cenários e dependentes foram afetados. Execute novamente os testes e obtenha novos pareceres quando necessários. Atualize o registro com o commit, comando, ambiente, resultado e hash da nova evidência, sem reescrever um resultado histórico como se tivesse ocorrido no novo SHA. Hash de arquivo confirma correspondência de bytes, não execução nem abrangência do teste. Com histórico completo, exemplos para investigar a deriva são:

```bash
git diff --name-status SHA_TESTADO HEAD
git diff SHA_TESTADO HEAD -- docs/ openspec/coverage/
sha256sum openspec/evidence/CAMINHO_DO_ARTEFATO
python3 scripts/agent-evidence.py invalidate
python3 scripts/check-progress.py --json
```

Substitua o SHA e o caminho pelos registrados e compare o digest com `sha256` no resultado. A ferramenta de invalidação é apoio à análise, não substitui a revisão do conteúdo e do escopo.

Para T2, identifique o cenário e o nível exigidos pelo manifesto, o commit exato, ambiente, imagem por digest, comandos, critérios esperado e observado e artefatos sanitizados. Registre falhas, cancelamentos e limitações. Prove apenas o que o ambiente e os testes executados cobrem. T0, cache, build isolado ou ausência de execução não demonstram T2. Sem runtime ou evidência suficiente, mantenha o aceite pendente ou bloqueado conforme o registro aplicável.

Integre frequentemente por PRs curtos para `develop`, respeitando dependências e evitando pilhas longas. Antes de encerrar um PR aparentemente redundante, confira sua base e head, a ancestralidade e os commits exclusivos. Um diff vazio ou conteúdo semelhante não demonstra que os SHAs referenciados estão preservados:

```bash
git fetch origin develop
git merge-base --is-ancestor SHA_DO_HEAD origin/develop
# Código de saída 0 indica ancestralidade. Outro resultado exige investigação.
git log --oneline origin/develop..SHA_DO_HEAD
git diff --stat origin/develop...SHA_DO_HEAD
gh pr view NUMERO --repo marcelokarval/postgres --json baseRefName,headRefOid,mergeable,statusCheckRollup
```

Após integrar uma dependência, avalie retarget do PR seguinte para `develop`. Confira novamente a árvore, o diff, os commits exclusivos e os checks no novo contexto. Aguarde a CI aplicável no head e na base efetivos e respeite as proteções configuradas, sem presumir que checks antigos permanecem válidos. Para registros que dependem de ancestralidade, use merge commit quando disponível e autorizado, preservando os SHAs. Não use squash como substituto da preservação dos commits referenciados. Confirme também a estratégia permitida pelo repositório antes do merge.

Após cada merge, atualize a referência de `develop`, confira o merge e a ancestralidade dos commits registrados, rode os verificadores relevantes no resultado integrado e examine o estado da CI. Reavalie documentação, índices, evidências e PRs dependentes. Registre bloqueios e resultados no escopo real. Para mudanças na distribuição, confira também os runs e limites descritos nos guias PG18 e Nix vinculados acima.

```bash
git fetch origin develop
git show --no-patch --format=fuller origin/develop
git merge-base --is-ancestor SHA_REFERENCIADO origin/develop
git switch --detach origin/develop
python3 scripts/check-progress.py --json
python3 scripts/check-platform-docs.py
gh pr checks NUMERO --repo marcelokarval/postgres
```

Execute o checkout destacado em uma worktree limpa e dedicada. Verifique também os checks do push em `develop`, pois os checks do PR não demonstram por si só o resultado pós-merge.

## CLI de evidência

Após a integração dos utilitários, execute consultas e preparação de evidências preferencialmente na worktree coordenadora sincronizada com o estado integrado e o histórico completo. Reservas de trabalho devem identificar a worktree do responsável. Exemplos a partir da raiz da worktree:

```bash
python3 scripts/agent-queue.py list --json
python3 scripts/agent-queue.py reserve --task deliver-durable-events/1.1 --owner agente-a --worktree /caminho/worktree --path caminho/exclusivo
python3 scripts/agent-queue.py prepare --task deliver-durable-events/1.1 --owner agente-a --worktree /caminho/worktree
python3 scripts/agent-queue.py review --task deliver-durable-events/1.1 --owner agente-a --worktree /caminho/worktree --technical revisor-tecnico --semantic revisor-semantico
python3 scripts/agent-queue.py wait-runtime --task deliver-durable-events/1.1 --owner agente-a --worktree /caminho/worktree --reason "runtime indisponível"
python3 scripts/agent-queue.py release --task deliver-durable-events/1.1 --owner agente-a --worktree /caminho/worktree
python3 scripts/agent-evidence.py candidate --task deliver-durable-events/1.1 --commit SHA_COMPLETO --scope caminho/exclusivo --result /caminho/resultado.json
python3 scripts/agent-evidence.py invalidate
python3 scripts/agent-evidence.py metrics
```

`--path`, `--scope` e `--result` podem ser repetidos; substitua todos os exemplos por valores reais. A fila usa por padrão estado no diretório Git comum às worktrees; `--state FILE`, antes do subcomando, permite selecionar outro arquivo. `release` recebe tarefa, dono e worktree; use-o somente após coordenar a entrega ou cancelamento. `review --task ID --owner N --worktree P --technical N --semantic N` associa revisores distintos entre si e do autor, mas não registra parecer ou aceite; `wait-runtime --task ID --owner N --worktree P --reason TEXTO` registra bloqueio. Os estados são `reserved`, `prepared`, `awaiting_review` e `awaiting_runtime`. A fila usa lock e escrita atômica; reservas stale bloqueiam transições de preparação, revisão e espera, mas podem ser liberadas pelo titular com a mesma worktree mesmo quando estão stale. A fila reavalia progresso, portanto falha se o histórico referenciado estiver ausente. A lista distingue dependências de implementação e aceite; elegibilidade de implementação não significa prontidão de aceite.

Os exemplos de transição são sequenciais: `review` exige `prepared`; `wait-runtime` aceita `prepared` ou `awaiting_review`; `release` encerra a reserva e exige o mesmo dono e worktree. Para retomar trabalho em espera por runtime, use `prepare` após liberar a frente. Pareceres devem ser registrados separadamente. Uma reserva existente pode continuar válida em `IN_PROGRESS`, `IMPLEMENTED` ou `VERIFIED` com o mesmo dono, pré-requisitos e fingerprints atuais; esses estados não permitem novas reservas. `BLOCKED` ou `DONE`, mudança de dono ou fingerprint e reabertura de pré-requisito invalidam o avanço; apenas `release` pelo titular permanece disponível. A verificação compara os valores de dono e worktree informados, sem autenticar identidades. Inspecione a causa e coordene a liberação; a fila não altera o progresso.

Execute `candidate` no checkout que contém o commit exato testado. O candidato exige commit ancestral desse checkout e escopo idêntico ao commit, calcula fingerprint, hashes de escopo e artefatos e vínculo de revisão. O arquivo de resultado JSON contém `case`, `level`, `status`, `command`, `expected`, `observed`, `environment`, `artifact` e `image` em T2. O comando não executa os testes, não cria parecer e não altera `progress.json`. `invalidate` relata deriva direta e dependentes transitivos; `metrics` apenas lê DONE declarado e timestamps disponíveis. Ambos são instrumentos de inspeção, não validação de aceite. Execute o verificador de progresso e confronte a evidência com o diff.

No CI, o job de rastreabilidade gera os relatórios JSON da fila, métricas e invalidação e publica os três no artefato `agent-queue`. Se a geração de qualquer relatório falhar, o job falha; os relatórios não demonstram aceite nem execução de testes por si só. A fila no runner reflete o estado Git comum daquele checkout, que não é compartilhado automaticamente com outras máquinas.

## Pacotes e previsão

| Pacote | Condição e coordenação | Prova e limite |
|---|---|---|
| Governança | Coordenação serializa entradas e catálogo; GOV-01 1.1–1.3 abre 1-lab e 2A | Revisões e evidências por cenário; governança integral abre o aceite da Wave 1 |
| Distribuição, instalador e domínio | Preparações 1.1 antecipadas abaixo; reservar manifests e migrations | T0 não substitui imagem e PG18 T2 |
| 1-lab e 2A | Após GOV-01; coordenar contratos e fixtures | T1 e mock não provam paridade ou API real |
| Eventos, 2B, Wave 4 e 5 | Seguir gates e marcos do plano | 2B e paridade exigem integração real; prontidão exige as dependências |

A fila limita a quatro tarefas em execução (`reserved` ou `prepared`), uma por frente: `infra`, `ddl`, `api` e `events-lab`. A transição para `awaiting_review` ou `awaiting_runtime` libera a vaga da frente, mas preserva a reserva da tarefa e dos caminhos, inclusive colisões de diretórios ancestrais. Retomar de `awaiting_runtime` para `prepared` exige vaga livre na frente; coordenar antes de liberar ou retomar uma reserva.

Antes do fechamento integral de GOV, após aprovação de GOV 1.3, 2.3 e 3.3, estas três preparações da Wave 1 podem começar:

- `make-ddl-installs-atomic` 1.1: definir manifesto DDL, sem executar ou aceitar a instalação; a coordenação mantém o formato compartilhado.
- `enforce-domain-invariants` 1.1: especificar compatibilidade de identidade e exclusão; comportamento de banco e homologação permanecem pendentes.
- `harden-pg18-distribution` 1.1: preparar pins e mapa de build preservando variantes; smoke, runtime e aceite permanecem pendentes.

Preparações isoladas adicionais, sujeitas à reserva e à confirmação dos pré-requisitos pela fila:

- `deliver-durable-events`: 1.1 registro/envelope, 2.1 cursor/protocolo, 3.1 worker com doubles e 4.1 adaptadores com doubles.
- `add-fastapi-contracts` 2.2: adaptador e pool com doubles.
- `verify-platform-readiness` 2.1: dataset e carga sintéticos.

Todas exigem GOV 5.1 e API 3.1 aprovados; API 2.2 exige também API 2.1 e domínio 2.2. A preparação não ativa serviços, PGMQ, worker ou cron e não inclui testes reais ou homologação T2. Integração e aceite mantêm os gates e evidências originais. Consulte a fila e o progresso antes de executar, pois o estado pode mudar.

A métrica baseada em commits e DONE declarado é aproximação, não medição completa de esforço. A projeção separa tarefas T2 das demais: para cada classe que ainda tenha tarefas pendentes são necessários pelo menos três timestamps distintos nessa classe, produzindo dois intervalos observados. Sem amostra suficiente em qualquer classe pendente, a previsão fica indisponível. Informe amostra, intervalo, bloqueios e gargalo; não extrapole throughput paralelo como prazo garantido nem altere dependências para atingir uma data.

## Consolidação histórica PRs #3–13

A sequência é uma fotografia, não prova de merge ou de resultado atual. O [registro histórico da Wave 0](../governance/encerramento-wave-0.md), o [progresso](../../openspec/coverage/progress.json), os guias de [projeções de domínio](domain-projections.md) e [ciclo de vida do laboratório](lab-lifecycle.md) e o [guia de ações](../governance/pg18-actions.md) registram escopos e limites. Consulte cada PR e seu SHA antes de integrar ou repetir provas.

No snapshot informado, PR #4 `ci/pg18-only` estava em `b805d41212c8dcef217883ff7396f2dea252945b` e PR #5 `spec/wave-0-3` em `d4f4a99e4b9d3796b4279076c8113d0533c7a741`, com `mergeable=false`. As branches #5–#13 não incorporaram as alterações recentes de #4 para separação de jobs e daemon; #13 adicionou compatibilidade, sem resolver automaticamente a integração. Antes de integrar, conferir bases e diffs reais, resolver divergências e repetir testes sobre o SHA integrado. Mudança em `.github/workflows/pg18-validation.yml` requer revalidar DIST 3.1 e 3.2; evidência anterior permanece histórica e não aprova a nova revisão. Confirme novamente o estado no GitHub, que pode mudar.

## Diagnóstico de rastreabilidade do PR 20

No run [51076253023](https://github.com/marcelokarval/postgres/actions/runs/51076253023), job `157709361373`, `test_BR_SEMANTIC_OK_EX` falhou porque o primeiro resultado de `glob` podia ser uma especificação fora do catálogo homologado, como `optimize-agent-delivery`; alterar essa fonte não necessariamente invalida uma revisão semântica. O teste agora resolve `BR-MAP` pelo escopo homologado na cópia temporária, altera explicitamente seu primeiro `**WHEN**`, confirma a mudança e exige o erro específico `BR-MAP stale semantic review`, independentemente da ordem de descoberta de arquivos. As fontes oficiais, hashes e progresso não são alterados. Valide localmente com `python3 scripts/test-governance-proof.py` e repita o job de rastreabilidade no SHA integrado; teste local não comprova que o CI remoto passou.
