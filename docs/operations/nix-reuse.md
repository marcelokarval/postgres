# Reuso de builds Nix no CI PG18

<!-- impact: infra governance -->

O namespace `pg18-nix-v2` separa Nix 2.34.6, SO, hash de `flake.lock` e variante (`full` ou `slim`) antes do ID e tentativa da execução. Cada build tenta primeiro sua chave exata e depois um prefixo restrito à mesma variante e ao mesmo lock; o Nix determina os caminhos válidos para as entradas atuais. Após um build bem-sucedido, cada variante salva um snapshot. Os quatro checks aguardam a matriz e restauram somente a chave `full` exata da mesma execução e tentativa, sem salvamentos redundantes; o Docker restaura somente a chave `slim` exata. Uma nova tentativa pode não encontrar o snapshot anterior. Se um build falhar, os checks ainda são tentados quando a auditoria de fontes passou e a execução não foi cancelada; Docker exige sucesso das dependências.

Em PR, o cache salvo pertence a `refs/pull/N/merge` e não pode alimentar `develop` ou outros PRs. Após integrar esta alteração em `develop`, execute um push que corresponda aos filtros de paths ou `workflow_dispatch` em `develop`, para alimentar snapshots compartilháveis de ambas variantes. Não promova caches de refs de PR. As [regras de escopo do GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) determinam quais caches cada execução pode ler. O workflow mantém `contents: read`, sem segredos ou permissões extras.

No job Docker, `PG18_DOCKER_NIX_SEED=1` consulta o outPath slim no store restaurado. Se estiver presente e houver espaço suficiente, a closure é exportada para um diretório temporário privado e fornecida como contexto BuildKit; o builder importa a closure e ainda executa o build da imagem e o harness Docker. Se o output estiver ausente ou faltar espaço, segue um build frio. Falhas na avaliação do outPath, na consulta, na exportação ou na importação da closure encerram a validação; exceder o limite do arquivo também causa falha na exportação. O arquivo comprimido tem limite de 4 GiB, e o diretório é removido na saída normal, falha ou sinais capturáveis. O build local sem seed continua disponível.

```mermaid
flowchart TD
    A[Avaliar outPath slim] --> B{Avaliação passou?}
    B -->|Não| X[Encerrar validação com erro]
    B -->|Sim| C{Output local válido?}
    C -->|Não| F[Build Docker frio]
    C -->|Sim| G{Espaço suficiente?}
    G -->|Não| F
    G -->|Sim| D[Consultar, exportar e importar closure]
    D -->|Erro ou limite excedido| X
    D -->|Sucesso| H[Build da imagem Docker]
    F --> H
    H -->|Erro| X
    H -->|Sucesso| E[Harness dedicado PG18]
    E -->|Falha ou cancelamento| X
    E -->|Sucesso| I[Registrar evidência por SHA]
```

## Incidente do PR #22 e diagnóstico

No [run 51689624473, job 159901687433](https://github.com/marcelokarval/postgres/actions/runs/51689624473/job/159901687433), em 25/12/2026 UTC, após restaurar o snapshot slim, a closure exportada como seed continha 180 paths e 303.472.277 bytes; a importação do seed terminou com sucesso. A etapa `14-docker-build` terminou em 92 segundos, de 04:38:01 a 04:39:33 UTC. A etapa `15-docker-image-test` começou às 04:39:33 e foi cancelada às 10:35:04 ainda compilando `wrappers-0.6.0`. O restore e a importação bem-sucedidos explicam apenas o seed e não demonstram conclusão do harness ou T2. O app multi traz dependências legadas que podem exigir builds adicionais fora da closure slim.

O fluxo proposto usa o app dedicado `docker-image-test-pg18`, com o mesmo harness e seleção de testes PG18, cliente slim e `pg_regress` específicos de PG18. Ele aceita somente `Dockerfile-18`, sem `--target`. Em uma nova execução no SHA integrado, verifique independentemente o alvo invocado e suas dependências, restore e importação, conclusão do build da imagem e todos os resultados do harness; compare horários e derivations compiladas. Cancelamento ou ausência de logs de conclusão não são aprovação. O seed não garante que todas as dependências do harness estejam no cache.

Confira nos logs chave, restore/save, disponibilidade do outPath antes do build, exportação e importação do seed, tempos, espaço e recompilações. A presença do output local não garante que tenha vindo do cache nem comprova testes. Restore/save são best effort; miss, eviction, quota ou falha podem deixar o build frio. O cache contém inputs do store e nunca deve receber segredos. O comportamento e a economia precisam ser medidos no Actions para o SHA efetivo. O limite de 360 minutos por job não garante conclusão; misses podem recompilar e expirar. A otimização não aumenta concorrência de compilação nem altera swap ou limites de memória.

Os testes locais de política e dispatcher são `python3 scripts/test-workflows.py` e `python3 scripts/test-pg18-ci-impact.py`; não provam hit real ou paridade dos artefatos. Para BR-CICACHE e BR-CIKVM ainda são necessárias execuções cold e warm em ambiente compatível, com chave, proveniência, tempos, manifestos e equivalência dos artefatos; falhas, cancelamentos e ausência de evidência não são PASS. Consulte [auditoria de fontes e cache](../pg18-nix-sources.md) e [impacto na CI](pg18-impact.md).

## Cobertura dos checks e dependências

No run 50865188906, a interseção das linhas `building '/nix/store/...drv'` de PGMQ e PostGIS foi de 2.337 caminhos distintos; a interseção de PGMQ com full foi de 458 e a de packages com full, 578. Esses números descrevem linhas de build observadas, não o grafo completo nem economia garantida. Os antigos `ext-pgmq` e `ext-postgis` testam upgrade em PG15, PG17 e OrioleDB; não comprovam execução em PG18. Eles permanecem disponíveis em `--phase checks-legacy-upgrades --skip-docker-build --skip-docker-test`, como lane manual independente. Os cinco checks de extensões existentes continuam obrigatórios e são regressões de upgrade legado, não smokes PG18.

Os gates de PGMQ e PostGIS agora usam `ext-pg18-pgmq` e `ext-pg18-postgis`: iniciam um cluster temporário com o pacote full real, socket Unix privado, TCP desabilitado e major verificada; criam as extensões e verificam send/read/archive ou geometria e SRID. O cluster é parado e removido ao sair. Os harnesses full e slim usam o pacote PG18 selecionado nas substituições do servidor e ferramentas pg_regress e pg_isolation_regress do PG18; os demais majors mantêm sua configuração anterior. Esses smokes não substituem a prova de upgrade legado nem o teste real das derivations, que ainda precisa de execução Nix em runner compatível.

A prova DDL hospedada executa as variantes `vanilla` e `geo` separadamente. A variante geo instala PostGIS e exige no log a linha integral de sucesso espacial; ambas conferem o binário PostgreSQL 18.7 após a instalação. A seleção de impacto exige as duas variantes. A execução dessas imagens e o resultado espacial no SHA integrado ainda devem ser verificados no CI.
