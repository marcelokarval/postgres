# Operação do GitHub Actions para PG18

<!-- impact: governance infra -->

Este guia serve a pessoas e agentes. Consulte também [fontes Nix](../pg18-nix-sources.md), [governança](index.md), [laboratório PGlite](../testing/karval-pglite.md), [SDKs](../contracts/sdk-2a.md) e [política de integração e entrega](../operations/agent-delivery.md). Como referência histórica, a revisão do PR #4 usou o commit `74abba3d31dbb3f30436345414350774c9ef34ac`. Confirme o arquivo efetivamente presente no SHA executado. `develop` é a branch principal deste fork.

## Decisão e limites de evidência

O verde do PR #7 cobre a governança, o mock e o laboratório T0/T1 executados naquele SHA; não comprova a validação T2 do PR #4, a imagem PG18 ou o runtime Docker. T0 verifica artefatos; T1 exercita o subconjunto PGlite; T2 exige PG18 real e evidência própria. A RC1 e provas locais anteriores não equivalem a aprovação de CI, produção, VPS ou de outra revisão.

A execução [50568691228](https://github.com/marcelokarval/postgres/actions/runs/50568691228) terminou cancelada após 2h00m12s, compatível com o teto então configurado de 120 minutos. A auditoria das 35 fontes e o build full passaram; o full levou cerca de 70m50s. Após cerca de 48m09s, o slim ainda compilava wrappers quando ocorreu o cancelamento. Os checks e o job Docker não rodaram. Esse resultado justifica ampliar o orçamento e melhorar a visibilidade, mas não comprova que o slim seria bem-sucedido nem que a nova execução terminará dentro do prazo. A execução [50615368170](https://github.com/marcelokarval/postgres/actions/runs/50615368170) foi cancelada ao atingir o limite de seis horas. Full, slim, `pg_jsonschema` e `pgaudit` concluíram; a etapa `05-ext-pgmq` foi interrompida enquanto compilava wrappers e Docker ficou skipped. Isso não demonstra erro do PGMQ nem sucesso da validação completa. Consulte o [diagnóstico do run](../operations/pg18-run-50615368170.md) e confirme tentativa e SHA ao comparar execuções.

```mermaid
flowchart TD
    A[Identificar PR, SHA e tentativa] --> B[Consultar jobs e logs]
    B --> C{Qual validação?}
    C -->|Governança, mock ou PGlite| D[Verificar T0 e T1]
    C -->|Imagem PG18| K[ShellCheck dos harnesses full e slim]
    K --> L{Preflight passou?}
    L -->|Não| M[Bloquear jobs dependentes]
    L -->|Sim| E[Sources, full, slim e checks]
    M --> J[Corrigir e executar novamente]
    E --> F{Fases concluídas?}
    F -->|Sim| N[Baixar e verificar seed obrigatório]
    F -->|Não| H[Diagnosticar falha ou timeout]
    N -->|Erro de seed| H
    N -->|Seed validado| O[Build da imagem Docker]
    O -->|Falha| H
    O -->|Sucesso| G[Executar harness PG18 dedicado]
    G -->|Falha ou cancelamento| H
    G -->|Sucesso| I[Registrar evidências por SHA]
    D --> I
    H --> J[Corrigir e executar novamente]
```

## Prova Docker do PR #17

O [run 52124586984, job Docker 161299379986](https://github.com/marcelokarval/postgres/actions/runs/52124586984/job/161299379986), passou no head `128bb9e5ed6f353909a781d6f8ec5ae8bf42b499` do PR #17 em `marcelokarval/postgres`. O artifact `pg18-slim-seed-52124586984-1`, ID `17989566064`, tinha ZIP de 303.441.621 bytes. O SHA-256 verificado corresponde ao arquivo `seed.nix.gz` dentro do ZIP, não ao digest do ZIP. O seed foi importado no host e no builder. O build da imagem levou 315 segundos e o harness dedicado passou 50 de 50 testes em 23 segundos.

O checkout executado foi o merge sintético `refs/remotes/pull/17/merge` em `2997eef433fa91127fbbeb92ad3872ea11155f9d`, que une o head à base `25510c893ae3be1091b4ed9e14f0860756f4c1f4`. O merge definitivo em `develop` é `c3abd440c4b1e6434acb8f1493a7786bae424467`, após redirecionar o PR de `feat/readiness-synthetic` e comparar as árvores. A prova registrada é do checkout sintético e do run identificados. Ela não equivale a homologação de release nem a smoke full/RC1, e não comprova uma execução no commit de merge. Siga a [política de integração e entrega](../operations/agent-delivery.md) ao conferir base, ancestralidade e evidências.

Ao reexecutar, confirme SHA e tentativa, artifact e digest, importação e outPath no host e no builder, build e resultados do harness. Registre tempos e recursos. Reexecute quando mudar código, lock, workflow, imagem ou harness de forma relevante, quando for exigida evidência de outro SHA, ou após falha, cancelamento, expiração do artifact ou ausência dos outputs. Se o Docker isolado não receber seed ou outputs, execute o slim com seus dependentes ou o workflow completo. Investigue o primeiro erro e não declare sucesso para fases omitidas.

## Interrupção Docker no PR #17

No [run 51959018747, job 160826413625](https://github.com/marcelokarval/postgres/actions/runs/51959018747/job/160826413625), o cache teve miss às 22:04:35 UTC em 26/12/2026 e `14-docker-build` começou frio às 22:05:17. O runner registrou shutdown às 00:48:53 UTC em 27/12, com código 143, sem execução de `15-docker-image-test`. A causa do desligamento não está estabelecida e não há evidência de sucesso T2. Em novo run, confirme SHA e tentativa, artifact, checksum e importação, build da imagem e conclusão do harness; registre tempos, espaço e memória.

## Cancelamento Docker no PR #21

No [run 51463217619](https://github.com/marcelokarval/postgres/actions/runs/51463217619), os demais jobs passaram. O job Docker iniciou às 04:40:47Z e foi cancelado às 06:40:59Z enquanto compilava wrappers, sob o limite então vigente de 120 minutos. O cancelamento não demonstra falha funcional nem conclusão do runtime. O limite atual é 360 minutos, e a tentativa de seed slim não substitui o build da imagem nem o harness. A prova posterior do PR #17 está registrada acima e não altera o resultado histórico deste run.

## Cancelamento Docker no PR #22

No [run 51689624473, job 159901687433](https://github.com/marcelokarval/postgres/actions/runs/51689624473/job/159901687433), em 25/12/2026 UTC, após o restore do snapshot slim, a closure exportada como seed continha 180 paths e 303.472.277 bytes, e a importação do seed passou. `14-docker-build` executou de 04:38:01 a 04:39:33 UTC (92 segundos); `15-docker-image-test` começou às 04:39:33 e foi cancelada às 10:35:04, ainda compilando `wrappers-0.6.0`. O app multi inclui dependências legadas; o build da imagem concluído e a importação do seed não comprovam conclusão do harness nem T2.

O fluxo atual usa `docker-image-test-pg18`, com o mesmo harness e seleção de testes PG18, cliente slim e `pg_regress` específicos de PG18. O app aceita somente `Dockerfile-18`, sem `--target`. Ao repetir a execução para o SHA exigido, confirme o alvo e suas dependências, os resultados de restore/importação, o build da imagem e a conclusão de cada teste do harness. Investigue a primeira derivation e o tempo de cada etapa. Não converta cancelamento em aprovação. Veja [reuso Nix](../operations/nix-reuse.md).

## Incidente de decodificação lógica no PR #18

No [run 50983548337](https://github.com/marcelokarval/postgres/actions/runs/50983548337), no SHA `e9e42bb717a1982df6f33c656558201bf46646ea`, pg_regress passou 49 de 50 testes: `wal2json library may not be used as an output plugin` impediu a criação do slot lógico; o erro posterior de slot ausente é consequência. No pgTAP, o erro ficou no `debug.log` e a fase continuou porque o `psql` rodava sem `ON_ERROR_STOP`. Docker ficou skipped, portanto essa execução não comprova o runtime da imagem. Identifique sempre o primeiro erro e o resultado de cada fase, sem transformar mensagens consequentes, saída vazia ou etapas omitidas em aprovação.

PG18.6 e posteriores exigem autorização do plugin em `output_plugin_libraries`. A correção proposta inclui `wal2json` junto aos padrões `pgoutput` e `test_decoding`, restrita aos caminhos PG18. Para PG18/`wal2json`, o loop pgTAP agora usa `psql -X -v ON_ERROR_STOP=1` e falha explicitamente em erro SQL. O mapa Docker contém 11 bibliotecas, incluindo `wal2json.so`; o smoke emite e lê uma mensagem transacional. A confirmação exige novo run no SHA corrigido e prova de que os pacotes full/slim e a imagem carregam e executam o plugin. Consulte [wal2json](../operations/wal2json.md) para diagnóstico e prova do slot. A correção estática não altera o resultado histórico nem constitui aprovação T2.

## Inventário e execução

| Workflow | Função e condições |
|---|---|
| `ci.yml` | Requisitos de merge, alvos PG18, inventário e testes de política; PR, merge group, push em develop e manual. |
| `check-shellscripts.yml` | ShellCheck dos scripts previstos; confira eventos no arquivo. |
| `openspec-coverage.yml` | Rastreabilidade, progresso, documentação e Mermaid; em #7 também mock, laboratório PGlite e SDKs. PR, push em develop e manual. |
| `pg18-validation.yml` | Hosted Ubuntu 24.04: fases Nix e depois Docker; manual e PR/push conforme filtros de caminhos. |
| `pg18-validation-self-hosted.yml` | Execução manual em `[self-hosted, karval-pg18-x64]`; requer runner próprio disponível e confiável. |
| `update-flake-lock.yml` | Manutenção manual: gera candidato de lock como artifact para revisão, não faz promoção automática. |

O inventário é versionado em `openspec/coverage/workflows.json`. `scripts/check-workflows.py` compara arquivos, eventos e runners, valida permissões `contents: read`, dependências entre jobs e referências fixadas; `scripts/test-workflows.py` testa essa política. Actions externas usam SHA completo; actions compostas locais também são inspecionadas. A exceção explícita de subactions permite `nix-community/cache-nix-action/restore` e `/save` fixadas em SHA: não aceite referências arbitrárias ou tags mutáveis. O instalador composto efêmero instala Nix 2.34.6 em modo daemon; o composto self-hosted verifica toolchain local. No PR #3, jobs ficaram em fila porque os runners Blacksmith estavam indisponíveis. Foram removidos quatro workflows herdados: `cli-smoke-test`, `docker-image-test`, `nix-build` e `nix-eval`. A remoção inicialmente deixou `openspec/coverage/workflows.json` desatualizado e fez o OpenSpec falhar; o commit `3b2a496` corrigiu o inventário. Para evitar repetição, atualize inventário e workflows juntos e execute os verificadores acima. O workflow hospedado do #4 usa `ubuntu-24.04`; não presuma Blacksmith, e confirme runners e inventário no SHA executado.

Historicamente, o #4 previa um job combinado de até 360 minutos e Docker separado de 120 minutos. No fluxo atual, o preflight executa ShellCheck nos harnesses reais full e slim antes da auditoria; uma falha bloqueia os jobs dependentes. A auditoria precede a matriz full/slim; os quatro grupos de checks aguardam a matriz e ainda são tentados se um build falhar, desde que a auditoria passe e a execução não seja cancelada. Docker exige sucesso de sources, builds e checks e dispõe de 360 minutos. Cada job Nix hospedado tem limite de 360 minutos. O workflow self-hosted manual tem um único job dedicado de até 720 minutos; veja [runner](../operations/runner18.md) e [reuso Nix](../operations/nix-reuse.md). Esses limites não provam conclusão nem homologação. Em `workflow_dispatch`, `docker_test=false` pula Docker: isso não é T2 completo. Em PR, uma nova execução do mesmo grupo pode cancelar a anterior; push/manual segue as regras de concorrência do workflow. Filtros de paths podem fazer uma alteração não disparar o workflow: ausência de execução não significa sucesso.

Com Nix 2.34.6, flakes, Python, ShellCheck e demais dependências instalados em Linux x86_64, na raiz e no SHA correto:

```bash
python3 scripts/check-workflows.py
python3 scripts/test-workflows.py
python3 scripts/test-pg18-sources.py
python3 scripts/test-pg18-harness.py
python3 scripts/check-pg18-harness.py
scripts/validate-pg18.sh --phase sources --skip-docker-build --skip-docker-test
scripts/validate-pg18.sh --phase full --skip-docker-build --skip-docker-test
scripts/validate-pg18.sh --phase slim --skip-docker-build --skip-docker-test
scripts/validate-pg18.sh --phase checks --skip-docker-build --skip-docker-test
scripts/validate-pg18.sh --skip-nix-builds
```

O [guia do preflight](../operations/pg18-harness.md) descreve a avaliação dos scripts reais e seus limites; consulte também o [executor T2](../operations/t2-executor.md). O preflight não substitui builds ou prova de runtime, nem altera resultados de execuções históricas.

Execute em ordem; uma fase isolada não comprova as anteriores. O último comando exige Docker funcional, constrói `Dockerfile-18` e executa o harness `docker-image-test-pg18` com Nix; envolve rede, recursos e um daemon Docker autorizado. Não instale, reinicie ou altere um daemon compartilhado sem escopo explícito. Sem Docker, KVM, rede ou recursos suficientes, registre o bloqueio e não substitua a prova por simulação. O fluxo self-hosted é manual e seu ambiente persistente exige cuidado adicional.

## Diagnóstico, cache e artifacts

```bash
gh run view 50568691228 --repo marcelokarval/postgres
gh run view 50615368170 --repo marcelokarval/postgres
gh run view 50615368170 --repo marcelokarval/postgres --log-failed
gh run download 50615368170 --repo marcelokarval/postgres --dir /tmp/pg18-artifacts
```

Confirme PR, head SHA, evento, tentativa, runner, job, passo, resultado e horário antes de comparar runs. Para uma execução ainda ativa, examine os passos visíveis e espere a conclusão para declarar resultado. Logs de `tmp/pg18-validation/` são enviados no artifact `pg18-sources-logs-<run_attempt>`, nos artifacts `pg18-<fase>-logs-<run_attempt>` das fases full, slim e checks (`checks-extensions`, `checks-pgmq`, `checks-postgis`, `checks-packages`), e em `pg18-docker-runtime-logs-<run_attempt>`; fases não iniciadas não geram seus artifacts, e cancelamento forçado pode impedir o upload da fase ativa. `summary.txt` e logs nomeados mostram START/DONE/FAIL, código de saída e métricas de disco e memória no início, fim e heartbeat a cada 60 segundos. Heartbeat demonstra atividade do monitor, não progresso nem sucesso do build. O monitor guarda o PID do `sleep 60`, trata TERM/INT, encerra esse filho e aguarda o processo do heartbeat quando o comando termina; isso evita deixar `sleep` órfão e atrasar o fim do passo. Para verificar regressão, execute uma fase curta e outra que falhe em ambiente descartável, confira que o status original é preservado, que há `DONE` ou `FAIL` conforme o caso e que nenhum `sleep` do monitor permaneceu. O marcador de sucesso do script é `DONE`, não `OK`.

O cache v7 usa `restore`/`save` no commit `7df957e333c1e5da7721f60227dbba6d06080569`; o namespace v2 inclui Nix, SO, hash do lock e variante antes de run e tentativa. Builds podem restaurar pelo prefixo da mesma variante e lock; checks pedem `full` exato da mesma execução e tentativa. Somente builds salvam. O cache é auxiliar e sujeito a miss, eviction, quota e falha; presença local do outPath não comprova sua origem. Em PR, o cache fica no escopo `refs/pull/N/merge`, sem alimentar develop ou outros PRs. Após integrar em develop, um push elegível ou `workflow_dispatch` em develop alimenta ambas variantes para reuso; veja as [regras de escopo do GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching).

No Docker hospedado, o slim exporta e publica a closure como artifact obrigatório. O consumidor recebe ID e SHA-256 como outputs independentes do arquivo, verifica o digest antes do BuildKit e importa a closure tanto no host para `nix run` quanto no builder, verificando o outPath em ambos. Ausência, divergência ou erro encerra o job; não há fallback frio nessa via. O artifact `pg18-slim-seed-<run_id>-<run_attempt>` é retido por sete dias. Um rerun da matriz publica artifact da nova tentativa. A disponibilidade dos outputs herdados em rerun apenas do Docker precisa de prova no Actions. Se estiverem ausentes ou o artifact tiver expirado, o job falha antes do build; reexecute o slim com seus dependentes ou o workflow inteiro. O modo local opcional pode seguir frio quando o output ou espaço faltam; erros de avaliação, consulta, exportação e importação falham. A exportação limita o arquivo comprimido a 4 GiB; acompanhe espaço e memória durante exportação, download e importação. O seed não comprova build, smoke ou T2 e não deve conter segredos. Consulte [reuso Nix](../operations/nix-reuse.md) para diagnóstico e limites.

Se falhar `00-sources`, examine URL e receita, confira upstream, commit e digest independentemente; não troque hash apenas para silenciar erro. Para build/check, identifique a primeira derivação e erro real, recursos e tempo restante. Para Docker, inspecione build e harness separadamente. Timeout, cancelamento, falta de runner, rede, disco e memória têm causas e ações distintas: registre evidência, corrija a causa e repita o trecho e a execução completa aplicável.

## Dependências, documentação e correções conhecidas

Mantenha PRs dependentes com a base correta e preserve os commits que registros de progresso referenciam. Não use squash em uma cadeia que depende de ancestralidade de SHA: primeiro estabeleça a ordem e uma estratégia que preserve os commits; após cada merge, confirme `git merge-base --is-ancestor <sha> HEAD` e rode `python3 scripts/check-progress.py`. Um checkout sintético ou histórico raso pode produzir `ValueError: unknown commit`; obtenha o histórico completo e confirme ancestralidade antes de alterar evidências. Esse erro também ocorreu neste checkout sintético; não é prova de que a tarefa esteja concluída ou inválida no repositório completo.

O SDK Dart é gerado a partir do OpenAPI com versão e checksum fixados; a correção de campos obrigatórios anuláveis pertence ao template determinístico, não a edições manuais do código gerado. O CI instala Dart verificado, restaura dependências e executa `bash examples/fastapi/scripts/test-sdks.sh`; veja os avisos upstream e limites de null no [guia](../contracts/sdk-2a.md). O PGlite 0.5.17 exige composição específica do preload para múltiplos nomes; falhas bloqueiam o laboratório, preservam a causa e podem exigir PG18. A prova pontual de `pgcrypto` com `pg_stat_statements` não autoriza extrapolação para workers, concorrência ou paridade. Revalide o contorno ao atualizar o engine.

Documente bloqueios com SHA, comando, ambiente, log, causa observada e próxima ação; não promova capacidade por ausência de evidência. Alterações de decisão, dependência ou estado exigem atualizar docs e diagramas pertinentes na mesma mudança, além de verificar o catálogo e as regras de OpenSpec. Nunca exponha segredos nos logs ou artifacts.
