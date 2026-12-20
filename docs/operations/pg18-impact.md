# Impacto de mudanças na CI PG18

<!-- impact: infra ddl lab -->

A CI calcula o diff com histórico completo e informa base, SHA do checkout, caminhos, áreas e verificações necessárias. Para PR usa o SHA base e o checkout da execução (normalmente o merge de teste); merge group usa sua base, push usa `before`. SHA base ausente, nulo ou indisponível bloqueia o relatório. Em execução manual não há diff presumido: todas as áreas são selecionadas. Renomeações são tratadas como remoção e adição. Caminho não classificado bloqueia o job para revisão do mapa.

| Área | Caminhos | Verificações selecionadas |
|---|---|---|
| Imagem | Dockerfile-18, stack Portainer `docker/postgres18.portainer.stack.yml`, flake, nix, instalador Nix efêmero e scripts de validação, paridade, promoção e infraestrutura, incluindo `scripts/swarm-profile.py` e seu teste, indicados no mapa | `pg18-validation.yml`: `pg18-build-and-checks` e `pg18-docker-runtime` |
| DDL | `database/ddl/`, `database/candidates/domain/`, `database/candidates/tenant/`, `database/candidates/jsonb/`, os candidatos PGlite tenant e JSONB e scripts DDL (incluindo histórico e teste de migração de domínio), provas Prop4You e extração indicados no mapa; SQL de inicialização PostgREST | `ci.yml:check-release-version` (T0); instalação DDL e regressão de domínio em PG18 ainda sem job CI próprio |
| Integração | `examples/fastapi/`, `packages/karval-pglite/`, `database/candidates/domain/`, `database/candidates/tenant/`, `database/candidates/jsonb/`, `docker/pg18-postgrest-rls/`, `tests/pg_upgrade/`, stack Portainer e scripts de provas e paridade indicados no mapa | `ci.yml:check-release-version`, `openspec-coverage.yml:mock-and-lab` e integração PG18 ainda sem job CI próprio |
| Bridge | `docker/pg18-postgrest-rls/` e scripts de smoke realtime e PostgREST indicados no mapa | integração bridge em PG18 ainda sem job CI próprio |
| Documentação | `docs/` (inclusive release), `nix/docs/` e entradas de documentação raiz declaradas | `ci.yml:check-release-version` e `openspec-coverage.yml:traceability`; `docs/` não seleciona Nix |
| Controle | scripts e testes de impacto e de resultados, `ci.yml`, arquivos de governança OpenSpec e arquivos CI declarados no mapa | `ci.yml:check-release-version` e `openspec-coverage.yml:traceability` |

O filtro real `nix/**` também dispara o workflow de imagem para `nix/docs/`: essas mudanças selecionam imagem e documentação. Já `docker/pg18-self-hosted-runner/` seleciona imagem no relatório, mas não consta no filtro automático do workflow hospedado; a validação self-hosted é manual. A stack Portainer, `scripts/enable-kvm-preflight.sh` e `cloud-init/pg18-runner-user-data.tpl.yaml` também não constam dos filtros automáticos do workflow hospedado.

O mapa exato está em `scripts/pg18-ci-impact.py`. A saída identifica requisitos, não resultados: jobs ausentes, não disparados, cancelados ou pulados são omissões, não PASS. Os filtros do workflow de imagem continuam independentes e podem não disparar para todo caminho selecionado. É necessária evidência da execução no SHA e perfil corretos; este relatório não é gate de promoção nem comprova T2. Testes T0 rodam em `ci.yml`, incluindo os testes do perfil Swarm, DDL atômico, plano DDL, identidade, resultados, histórico e migração de domínio. O mesmo job instala Node 24.24.0, executa `npm ci --ignore-scripts` em `packages/karval-pglite/` e roda os candidatos de domínio, tenant e JSONB em PGlite a partir da raiz; essas verificações não substituem instalação ou regressão em PG18.

Consulte [operações de Actions](../governance/pg18-actions.md). O guia descreve o SHA `74abba3d31dbb3f30436345414350774c9ef34ac` do PR #4; esse SHA de infraestrutura ainda está pendente de integração nesta linha. Confira o workflow existente no SHA executado, sem atribuir a ele as configurações futuras do #4.
