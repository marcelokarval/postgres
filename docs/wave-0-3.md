# Wave 0.3 • existência dos dados, clientes e laboratório

Em 20/12/2026, o responsável confirmou o PGlite Karval no escopo e pediu que os mocks descrevam regras e informação de existência. Esta revisão propõe o detalhamento técnico. As [18 decisões originais](../openspec/coverage/decisions.md) permanecem intactas.

<!-- impact: contracts lab infra governance -->

## O que mudou

A [linha de base de 156 regras](../openspec/coverage/scope-v2.json) já previa isolamento do mock, modelos compartilhados, idempotência, paginação, SDKs gerados e provas T0, T1 e T2. Faltava especificar como representar o conhecimento disponível sobre um dado e como verificar se a resposta preserva essa informação. A nova [matriz](../openspec/coverage/matrix.md) preserva todos os IDs anteriores e acrescenta 18 regras, cada uma com cenário de aceite e exceção. São 174 regras, 348 cenários específicos, 48 gerais e 254 tarefas. O progresso funcional vem do [registro de evidências](../openspec/coverage/progress.md).

| Área | Adendo | Entrega prevista |
|---|---|---|
| [Contratos](contracts/mock-existence.md) | 6 regras | Existência, escopo, ciclo e relações, catálogo de fixtures, Pydantic v2 e regeneração dos três SDKs |
| [PGlite Karval](testing/capability-matrix.md) | 5 regras | Pacote interno sobre PGlite, assets, preload, manifesto e comparação por caso |
| [Distribuição](../openspec/changes/harden-pg18-distribution/design.md) | 4 regras | Etapas observáveis, cache, duração e provas KVM |
| [Governança](governance/index.md) | 3 regras | Documentação no PR, divisão de responsabilidades e dois pareceres independentes |

## Decisão de leitura

O exemplo trata uma consulta por referência após autenticação e autorização do endpoint. Quem pode consultar o endpoint não recebe informação sobre a existência de dados de outro workspace sem concessão. O estado interno da fixture não integra a resposta pública.

```mermaid
flowchart TD
    Q["Consultar referência no escopo"] --> C{"Consulta concluída?"}
    C -->|Não| U["503 se indisponível. Existência desconhecida"]
    C -->|Sim| V{"Registro visível?"}
    V -->|Não| N["404 sem distinguir oculto de ausente"]
    V -->|Sim| Y["200 com projeção autorizada"]
```

## Como o frontend avança

```mermaid
flowchart TD
    R["Regras e cenários"] --> P["Modelos Pydantic v2"]
    P --> O["Snapshot OpenAPI aprovado"]
    P --> M["FastAPI com gateway mock"]
    O --> S["SDKs Python, TypeScript e Dart"]
    S --> A["Prova 2A no mock"]
    M --> A
    A --> B["Prova 2B com os mesmos cenários"]
    G["API real e transporte da Wave 3"] --> B
    B --> D{"Status, campos e efeitos coincidem?"}
    D -->|Não| F["Bloquear promoção"]
    D -->|Sim| E["Registrar evidência por cliente"]
```

Os exemplos contratuais precisam passar no mock e no cliente gerado antes do marco 2A. Repetir os testes em 2B contra a imagem real. Uma operação pendente expõe seu estado de processamento, sem afirmar que o recurso final já existe. T1 valida somente os casos elegíveis do laboratório.

## Quando atualizar a documentação

Na revisão de c6b0cdf, docs/ continha 337 arquivos Markdown e nenhum bloco Mermaid. O índice indicava junho de 2026. Os dois arquivos llms ainda apontavam para uma branch de bootstrap. A atualização do PR #4 incluiu o guia Nix e o README, mas não mudou AGENTS.md em relação ao #3. Essa amostra mostra manutenção manual desigual, sem estabelecer frequência para todo o histórico.

Atualize a fonte e o catálogo no mesmo PR que altera uma capacidade. Registre em docs/ o impacto ou a justificativa de ausência de impacto. A verificação de diff cobre os caminhos listados em [check-platform-docs.py](../scripts/check-platform-docs.py). Inclua na página alterada um marcador HTML como `<!-- impact: contracts lab -->` com as áreas afetadas entre `contracts lab ddl infra events governance`. O teste verifica as áreas declaradas e não interpreta a prosa. Fora dos caminhos monitorados, exigir a mesma atualização em revisão independente. A presença de uma página alterada não comprova precisão semântica. O revisor deve confrontar cada fluxo modificado com seu diagrama, regra e exceção e conferir o resultado renderizado.

```bash
python3 scripts/check-platform-docs.py --write
python3 scripts/check-platform-docs.py
python3 scripts/test-platform-docs.py
python3 scripts/check-spec-coverage.py
python3 scripts/check-progress.py
```

Os sumários mostram o prefixo SHA-256 do conteúdo da fonte. O SHA Git das provas de execução é separado. O verificador de links cobre destinos locais de links Markdown diretos, definições de referência e âncoras simples nos cinco pontos de entrada, guias desta wave, páginas de governança e índice OpenSpec. Não verifica HTML, URLs externas nem todo o acervo histórico. A CI analisa sintaxe Mermaid nos guias gerenciados.

## Revisão

O executor Terra 6.1 high reserva os arquivos da tarefa. Os revisores Sol 6.2 high avaliam separadamente o diff técnico e a semântica, com evidências por cenário. Nova revisão relevante invalida o parecer anterior. Se faltar modelo ou houver conflito, registrar bloqueio e responsável. O coordenador integra os pareceres e não promove uma proposta a capacidade entregue pela contagem de testes.
