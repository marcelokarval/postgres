# Reuso de builds Nix no CI PG18

<!-- impact: infra governance -->

O namespace `pg18-nix-v2` separa Nix 2.34.6, SO, hash de `flake.lock` e variante (`full` ou `slim`) antes do ID e tentativa da execução. Cada build tenta primeiro sua chave exata e depois um prefixo restrito à mesma variante e ao mesmo lock; o Nix determina os caminhos válidos para as entradas atuais. Após um build bem-sucedido, cada variante salva um snapshot. Os quatro checks aguardam a matriz e restauram somente a chave `full` exata da mesma execução e tentativa, sem salvamentos redundantes; o Docker não depende desse snapshot para receber o resultado slim. O cache é auxiliar, sujeito a miss ou falha; o transporte obrigatório para Docker é o artifact produzido pelo slim. O artifact `pg18-slim-seed-<run_id>-<run_attempt>` tem retenção de sete dias. O rerun da matriz publica artifact da nova tentativa. O reuso dos outputs do slim em rerun apenas do Docker precisa ser comprovado no Actions; não o presuma. Confirme a identidade e disponibilidade do artifact e a tentativa antes de comparar evidências. Se um build falhar, os checks ainda são tentados quando a auditoria de fontes passou e a execução não foi cancelada; Docker exige sucesso das dependências.

Em PR, o cache salvo pertence a `refs/pull/N/merge` e não pode alimentar `develop` ou outros PRs. Após integrar esta alteração em `develop`, execute um push que corresponda aos filtros de paths ou `workflow_dispatch` em `develop`, para alimentar snapshots compartilháveis de ambas variantes. Não promova caches de refs de PR. As [regras de escopo do GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) determinam quais caches cada execução pode ler. O workflow mantém `contents: read`, sem segredos ou permissões extras.

No workflow hospedado, o job slim exporta a closure para `seed.nix.gz` via `PG18_DOCKER_SEED_EXPORT_DIR` e publica um artifact para o job Docker. O ID do artifact e o checksum SHA-256 esperado são transmitidos como outputs independentes do arquivo. O checksum é conferido antes do BuildKit; a closure validada é importada também no host para o `nix run`, e seu outPath é verificado: arquivo ausente, digest ausente ou divergente, exportação, download ou importação malsucedidos encerram a validação. O builder exige o seed e verifica o outPath esperado após importá-lo. Uma falha do cache não autoriza build frio no Docker do CI; corrija o problema e repita os jobs necessários. Se o Docker isolado não receber os outputs ou o artifact tiver expirado, ele falha antes do build; reexecute o slim com seus dependentes ou o workflow inteiro. Confirme a proveniência, a tentativa e o SHA do código antes de usar evidências de rerun.

O modo local `PG18_DOCKER_NIX_SEED=1` continua opcional: consulta o outPath slim no store, exporta a closure se presente e houver espaço, e pode seguir frio quando o output está ausente ou falta espaço. Erros de avaliação, consulta, exportação ou importação continuam sendo erros. O seed comprimido tem limite de 4 GiB; planeje espaço para store, arquivo, download e importação e observe memória e disco nos logs. No modo local, a limpeza do diretório temporário ocorre na saída normal, falha ou sinais capturáveis. O seed não dispensa build da imagem nem o harness dedicado; não coloque segredos no cache ou artifact.

```mermaid
flowchart TD
    A[Build slim] --> B[Exportar closure e checksum]
    B -->|Falha| X[Encerrar com erro]
    B -->|Sucesso| C[Publicar e baixar artifact]
    C --> D{Arquivo e digest válidos?}
    D -->|Não| X
    D -->|Sim| E[Importar e verificar outPath no host e builder]
    E -->|Falha| X
    E -->|Sucesso| F[Build da imagem Docker]
    F -->|Falha| X
    F -->|Sucesso| G[Harness dedicado PG18]
    G -->|Falha ou cancelamento| X
    G -->|Sucesso| H[Registrar evidência por SHA]
```

## Execução comprovada no PR #17

No [run 52124586984, job Docker 161299379986](https://github.com/marcelokarval/postgres/actions/runs/52124586984/job/161299379986), o head do PR #17 era `128bb9e5ed6f353909a781d6f8ec5ae8bf42b499`. O artifact `pg18-slim-seed-52124586984-1`, ID `17989566064`, tinha ZIP de 303.441.621 bytes. O SHA-256 verificado corresponde ao arquivo `seed.nix.gz` dentro do ZIP, não ao digest do ZIP. A closure foi importada no host e no builder. O build da imagem levou 315 segundos e o harness dedicado concluiu 50 de 50 testes em 23 segundos. O checkout executado foi o merge sintético `refs/remotes/pull/17/merge` em `2997eef433fa91127fbbeb92ad3872ea11155f9d`, que une esse head à base `25510c893ae3be1091b4ed9e14f0860756f4c1f4`. Esses resultados pertencem àquela execução e àquele checkout.

O merge definitivo em `develop` é `c3abd440c4b1e6434acb8f1493a7786bae424467`, após redirecionar o PR de `feat/readiness-synthetic` e comparar as árvores. Consulte a [política de integração e entrega](agent-delivery.md) para verificar base, ancestralidade e evidências. A execução do PR não comprova automaticamente uma execução no commit de merge, homologação de release ou smoke full/RC1.

Para repetir a prova, identifique o SHA, a tentativa e o alvo executado. Confira o ID e o digest do artifact, a importação e o outPath no host e no builder, a conclusão do build e os 50 resultados do harness. Registre duração e recursos. Reexecute após alteração relevante no código, lock, workflow, imagem ou harness, quando a evidência exigida for de outro SHA, ou quando houver falha, cancelamento, artifact expirado ou outputs indisponíveis. Se faltarem seed ou outputs, execute novamente o slim com dependentes ou o workflow completo. Uma execução parcial não substitui as fases ausentes.

## Interrupção Docker no PR #17

No [run 51959018747, job 160826413625](https://github.com/marcelokarval/postgres/actions/runs/51959018747/job/160826413625), houve cache miss às 22:04:35 UTC em 26/12/2026, seguido de `14-docker-build` frio às 22:05:17. O runner registrou shutdown às 00:48:53 UTC em 27/12, com código 143; `15-docker-image-test` não ocorreu. O registro não estabelece a causa do desligamento nem comprova sucesso T2. Na próxima execução, confirme o artifact e digest, importação e outPath, conclusão de `14-docker-build` e de cada teste de `15-docker-image-test`, além de tempos, memória e espaço disponíveis.

## Incidente do PR #22 e diagnóstico

No [run 51689624473, job 159901687433](https://github.com/marcelokarval/postgres/actions/runs/51689624473/job/159901687433), em 25/12/2026 UTC, após restaurar o snapshot slim, a closure exportada como seed continha 180 paths e 303.472.277 bytes; a importação do seed terminou com sucesso. A etapa `14-docker-build` terminou em 92 segundos, de 04:38:01 a 04:39:33 UTC. A etapa `15-docker-image-test` começou às 04:39:33 e foi cancelada às 10:35:04 ainda compilando `wrappers-0.6.0`. O restore e a importação bem-sucedidos explicam apenas o seed e não demonstram conclusão do harness ou T2. O app multi traz dependências legadas que podem exigir builds adicionais fora da closure slim.

O fluxo atual usa o app dedicado `docker-image-test-pg18`, com o mesmo harness e seleção de testes PG18, cliente slim e `pg_regress` específicos de PG18. Ele aceita somente `Dockerfile-18`, sem `--target`. Ao repetir a execução para o SHA exigido, verifique independentemente o alvo invocado e suas dependências, restore e importação, conclusão do build da imagem e todos os resultados do harness. Compare horários e derivations compiladas. Cancelamento ou ausência de logs de conclusão não são aprovação. O seed não garante que todas as dependências do harness estejam no cache.

Confira nos logs chave, restore/save, disponibilidade do outPath antes do build, exportação e importação do seed, tempos, espaço e recompilações. A presença do output local não garante que tenha vindo do cache nem comprova testes. Restore/save são best effort; miss, eviction, quota ou falha podem deixar os builds Nix frios, mas não eliminam a exigência do artifact no Docker hospedado. O cache contém inputs do store e nunca deve receber segredos. O comportamento e a economia precisam ser medidos no Actions para o SHA efetivo. O limite de 360 minutos por job não garante conclusão; misses podem recompilar e expirar. A otimização não aumenta concorrência de compilação nem altera swap ou limites de memória.

Os testes locais de política e dispatcher são `python3 scripts/test-workflows.py` e `python3 scripts/test-pg18-ci-impact.py`; não provam hit real ou paridade dos artefatos. Para BR-CICACHE e BR-CIKVM ainda são necessárias execuções cold e warm em ambiente compatível, com chave, proveniência, tempos, manifestos e equivalência dos artefatos; falhas, cancelamentos e ausência de evidência não são PASS. Consulte [auditoria de fontes e cache](../pg18-nix-sources.md) e [impacto na CI](pg18-impact.md).

## Cobertura dos checks e dependências

No run 50865188906, a interseção das linhas `building '/nix/store/...drv'` de PGMQ e PostGIS foi de 2.337 caminhos distintos; a interseção de PGMQ com full foi de 458 e a de packages com full, 578. Esses números descrevem linhas de build observadas, não o grafo completo nem economia garantida. Os antigos `ext-pgmq` e `ext-postgis` testam upgrade em PG15, PG17 e OrioleDB; não comprovam execução em PG18. Eles permanecem disponíveis em `--phase checks-legacy-upgrades --skip-docker-build --skip-docker-test`, como lane manual independente. Os cinco checks de extensões existentes continuam obrigatórios e são regressões de upgrade legado, não smokes PG18.

Os gates de PGMQ e PostGIS agora usam `ext-pg18-pgmq` e `ext-pg18-postgis`: iniciam um cluster temporário com o pacote full real, socket Unix privado, TCP desabilitado e major verificada; criam as extensões e verificam send/read/archive ou geometria e SRID. O cluster é parado e removido ao sair. Os harnesses full e slim usam o pacote PG18 selecionado nas substituições do servidor e ferramentas pg_regress e pg_isolation_regress do PG18; os demais majors mantêm sua configuração anterior. Esses smokes não substituem a prova de upgrade legado nem o teste real das derivations, que ainda precisa de execução Nix em runner compatível.

A prova DDL hospedada executa as variantes `vanilla` e `geo` separadamente. A variante geo instala PostGIS e exige no log a linha integral de sucesso espacial; ambas conferem o binário PostgreSQL 18.7 após a instalação. A seleção de impacto exige as duas variantes. A execução dessas imagens e o resultado espacial no SHA integrado ainda devem ser verificados no CI.
