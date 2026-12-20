# Governança e autoridade documental

<!-- impact: governance infra lab contracts -->

O [catálogo versionado](authority.json) relaciona capacidades, responsáveis, estado, fonte e evidência. Os caminhos do JSON são relativos à raiz do repositório. O campo `owner` identifica a frente responsável pela manutenção, não uma aprovação pessoal. Uma evidência histórica comprova somente o escopo e o ambiente descritos no arquivo citado.

| Estado | Significado |
|---|---|
| `accepted` | Decisão ou capacidade aceita no escopo indicado e vinculada a evidência. Não implica PASS funcional atual. |
| `local-rc` | Release candidate com evidência local. Não indica aceite de produção. |
| `experimental` | Experimento ou prova limitada, sem promover seu resultado a contrato final. |
| `proposed` | Comportamento planejado ou pendente de implementação e aceite. |

A RC1 pura é uma imagem e stack de PostgreSQL 18 com provas locais e sem DDL de projeto. O pacote base é um substrato DDL reutilizável aplicado à base de dados alvo. Prop4You é um pacote de produto separado, com artefatos experimentais e provas de laboratório próprias. Uma prova de qualquer camada não comprova as demais nem um deploy produtivo.

```mermaid
flowchart TD
    I[Imagem PG18 e extensões compiladas] --> B[Pacote DDL base]
    B --> P[Pacote DDL Prop4You experimental]
    B --> A[Fachada SQL e consumidores]
    A --> H[Transporte HTTP]
```

As setas indicam dependência lógica ou consumo, não instalação automática nem um estado de implantação. PostgREST possui prova privada local. O contrato e a integração FastAPI pertencem ao plano proposto e não estão comprovados pela RC1.

As fronteiras são detalhadas nos ADRs de [instância única e federação futura](adrs/0001-instancia-federacao.md), [autoridade SQL e HTTP](adrs/0002-autoridade-sql-http.md) e [extensões e camadas DDL](adrs/0003-extensoes-camadas.md). O [plano OpenSpec](../../openspec/README.md), a [proposta](../../openspec/changes/add-platform-baseline/proposal.md), o [design](../../openspec/changes/add-platform-baseline/design.md), a [spec de governança](../../openspec/changes/add-platform-baseline/specs/platform-governance/spec.md) e as [tarefas](../../openspec/changes/add-platform-baseline/tasks.md) definem o trabalho pendente. Consulte também as [decisões ratificadas](../../openspec/coverage/decisions.md) e o [progresso e requisitos de evidência](../../openspec/coverage/progress.md).

O catálogo registra estado documental e de capacidade. Resultados PASS, FAIL ou BLOCKED são registrados por cenário, SHA, ambiente e nível de prova nos relatórios apropriados. Não atualizar o estado de uma capacidade apenas por existir uma referência ou uma prova antiga. Os cinco pontos são gerados por [check-platform-docs.py](../../scripts/check-platform-docs.py). Consulte o [registro](../../openspec/coverage/progress.json) para saber quais tarefas têm evidência revisada.

Os guias de [agentes](../platform/agents/README.md), [inventário](../platform/inventory/README.md), [PGlite Karval](../testing/karval-pglite.md), [mock FastAPI](../contracts/fastapi-mock.md) e [SDK 2A](../contracts/sdk-2a.md) estão catalogados como propostos ou experimentais. Eles orientam o trabalho em suas respectivas frentes, sem substituir a evidência e o aceite de cada capacidade. Os testes automatizados de inventário e onboarding integram a verificação de governança no workflow OpenSpec.

Os níveis de prova registram escopos distintos; resultados de um nível não concedem automaticamente aceite aos demais.

```mermaid
flowchart TD
    T0["T0: testes locais e contratos"] --> R["Registrar resultado e limites"]
    T1["T1: laboratório PGlite"] --> R
    T2["T2: PostgreSQL 18 real"] --> R
    R --> A["Revisar evidência e aceite"]
```

Os guias de [próximas ondas](../platform/next-waves.md), [assets Karval](../testing/karval-assets.md), [documentação de governança](../platform/governance-docs.md) e [provas de governança](../platform/governance-proof.md) detalham o trabalho proposto e seus limites de evidência.

O [registro de encerramento da Wave 0](encerramento-wave-0.md) reúne resultados históricos, limites e a sequência de revalidação; o estado atual de `add-platform-baseline/5.1` consta do [progresso](../../openspec/coverage/progress.json). O [guia de ações PG18](pg18-actions.md) orienta as operações da distribuição e seus limites.
