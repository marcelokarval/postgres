# Próximas ondas: imagem, laboratório e integração

<!-- impact: governance lab contracts infra -->

Este guia organiza trabalho proposto a partir das fontes do repositório; não é aceite nem substitui os requisitos, o [plano OpenSpec](../../openspec/README.md) ou o [registro de progresso](../../openspec/coverage/progress.md). A RC1 tem evidência local delimitada em [release](../releases/18.0.0.001-karval-pure-rc1.md). Não existe aqui afirmação de paridade ou prontidão para produção.

## Dependências e sequência

```mermaid
flowchart TD
    G["GOV-01: 1.1 a 1.3"] --> F[Governança completa]
    G --> L[1-lab T1 elegível]
    G --> A[2A contrato mock SDK]
    F --> I[Distribuição e instalador]
    F --> D[Invariantes de domínio]
    I --> E[Wave 3 eventos duráveis]
    D --> E
    A --> E
    E --> B[2B integração FastAPI]
    I --> P[Wave 4 comparação T1 T2]
    L -->|LAB-A 1.3| P
    E --> R[Wave 5 prontidão]
    B --> R
    P --> R
```

O diagrama resume gates: 1-lab e 2A exigem GOV-01 1.1–1.3, sem aguardar o encerramento completo da governança; as três frentes da Wave 1 exigem toda a Wave 0. A Wave 1 contém distribuição, instalação DDL atômica e invariantes de domínio, todas dependentes da governança. Wave 3 depende das três frentes e de 2A; 2B depende também de imagem, DDL e domínio. Wave 4 depende de LAB-A 1.3, distribuição e instalação atômica; Wave 5 também exige Wave 3. A tabela e regras completas estão no [plano](../../openspec/README.md). Cada marco exige evidência e revisão por cenário, não apenas arquivos existentes.

## Fontes do fork e inventário de extensões

| Fonte | O que permite verificar | Limite |
|---|---|---|
| [nix/config.nix](../../nix/config.nix), [flake.lock](../../flake.lock), [nix/ext/versions.json](../../nix/ext/versions.json) e [nix/ext](../../nix/ext/) | Pins e receitas candidatas do fork derivado de supabase/postgres | Uma entrada ou receita não prova inclusão nem versão instalada na imagem. |
| [Dockerfile-18](../../Dockerfile-18), [pacote Nix](../../nix/packages/postgres.nix) e [validação PG18](../../scripts/validate-pg18.sh) | Construção, publicação de artefatos e verificações existentes | A seleção no store precisa ser endurecida e comprovada no build específico. |
| [DDL de extensões](../../database/ddl/base/0002_extensions.sql) e [base](../../database/ddl/base/README.md) | Habilitação e registro no banco alvo | Compilação na imagem e habilitação no banco são etapas distintas. |
| [Matriz exploratória](../testing/capability-matrix.md) | 30 extensões consultadas, versões e resultado do ensaio PGlite 0.5.17 | 14 presenças/instalações e 16 indisponibilidades valem somente para aquele ensaio; não são suporte integral. |
| [Manifesto do laboratório](../../packages/karval-pglite/manifest.json) e [guia](../testing/karval-pglite.md) | Engine, socket, seed e perfis atuais: `core` com pgcrypto e `vector` com pgcrypto e vector | O experimento ampliado não equivale ao pacote atual; pgmq, pgjwt, DDL base e demais plugins não são instalados. A composição de preload é verificada; os perfis padrão não solicitam bibliotecas de preload. |

Por exemplo, o ensaio relata vector 0.8.7 frente à entrada 0.8.2 do fork, PostGIS 3.6.2 frente a 3.6.3 e pgmq 1.11.1 em ambos; pg_cron, pg_net e pg_jsonschema estavam indisponíveis no ensaio. Correspondência de versão ou instalação não prova comportamento equivalente. A classificação é por teste e requisito: `SUPPORTED` somente com prova aprovada, `REQUIRES_PG18` para requisito do PG18 real, `NOT_NEEDED` quando justificado e `UNVERIFIED` sem prova. Registre versões efetivas, configuração e diferença de resultados ou erros para cada comparação.

A [composição de preload](../testing/karval-assets.md) recusa nomes inválidos e conflitos e verifica o parâmetro carregado. Uma prova T1 específica reuniu pgcrypto e pg_stat_statements; isso não comprova todos os plugins. O pacote possui snapshots locais sintéticos, com verificação de identidade e fallback para seed, conforme o [guia](../testing/karval-pglite.md); não substituem restauração PG18. O manifesto mantém socket-roundtrip e paridade como `UNVERIFIED` e concorrência, workers, restore e I/O como `REQUIRES_PG18`.

```mermaid
flowchart TD
    T[Executar cenário] --> C{Requisito elegível em T1?}
    C -->|Sim| E[Comparar T1 e T2 por digest]
    C -->|Não| R[REQUIRES_PG18 e prova T2]
    E --> D{Resultados e evidências aceitos?}
    D -->|Sim| A[Registrar aceite por cenário]
    D -->|Não ou prova ausente| B[Bloquear aceite e registrar diferença]
    R --> D
```

A indisponibilidade do runner KVM também mantém bloqueada a promoção que depende de sua prova. Falhas de preload impedem iniciar o laboratório; um snapshot incompatível ou danificado é descartado e o seed é reconstruído.

## Plano de distribuição do pacote PG18

A [proposta](../../openspec/changes/harden-pg18-distribution/proposal.md), [design](../../openspec/changes/harden-pg18-distribution/design.md) e [spec](../../openspec/changes/harden-pg18-distribution/specs/pg18-distribution/spec.md) governam a execução:

1. Confirmar e documentar a minor PG18 mantida, origem, hashes, lock e compatibilidade de cada extensão; preservar linhas legadas e separar imagem, serviços e DDL de produto.
2. Construir artefatos de forma reproduzível e selecionar bibliotecas explicitamente; falhar para artefato obrigatório ausente ou múltiplos candidatos. Publicar manifesto com versões instaladas e digest imutável, verificando-o na imagem construída.
3. Validar orçamento de memória, conexões, preload e logs do perfil de operação antes de promoção. O design identifica `shared_buffers=3GB` diante de limite `2560M` como problema a resolver, não como configuração recomendada.
4. Tornar preparação, cache, build, testes e evidências observáveis; comparar execuções cold e warm com os mesmos gates, registrando SHA, ambiente, duração, resultados e proveniência. Cache é otimização, não evidência.
5. Executar homologação real em runner KVM compatível, registrar falhas e indisponibilidade como bloqueios e revisar evidências. A análise estática não substitui o runner nem um teste de restauração.

## FastAPI 2B e laboratório

[Mock 2A](../contracts/fastapi-mock.md) e [SDKs 2A](../contracts/sdk-2a.md) exercitam dados sintéticos e contrato proposto; não demonstram transação ou RLS real. Para 2B, integrar FastAPI, imagem identificada por digest, DDL e domínio com transporte da Wave 3. Reexecutar os mesmos cenários e clientes Python, TypeScript e Dart contra o sistema real, comparar status, campos, erros e efeitos persistidos e registrar SHA, fixtures e ambiente. Incluir autorização entre workspaces, recurso oculto versus ausente, indisponibilidade, paginação, idempotência concorrente, TTL e confirmação incerta, além de 202 durável e retomada SSE segundo as [tarefas](../../openspec/changes/add-fastapi-contracts/tasks.md). Diferenças ou prova ausente bloqueiam o aceite da regra; não adaptar o mock para ocultar divergências.

Para Wave 4, ampliar o manifesto existente para relacionar engine, plugins, assets e licenças, configuração, DDL e fixtures com hashes por teste; executar as mesmas entradas elegíveis em T1 e em PG18 real por digest, comparando resultados e classes de erro. Locks, concorrência, workers, scheduler, restore, I/O e desempenho requerem T2. A [spec de laboratório](../../openspec/changes/add-pglite-agent-labs/specs/agent-labs/spec.md) e a matriz determinam os critérios; teste pontual T1 não autoriza extrapolação.
