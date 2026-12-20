# Existência de dados em contratos e mocks

Este documento descreve o desenho proposto para `add-fastapi-contracts`; fixtures, rotas, SDKs e provas ainda não são entregas executadas. OpenSpec define comportamento, OpenAPI aprovado define a forma HTTP e PostgreSQL é autoridade dos invariantes e do estado persistente. A Wave 2A comprova contratos, mock e SDKs; a 2B comprova paridade com PG18 e transporte da Wave 3 antes do encerramento. O 202 da 2A é simulado; o real só é confirmado após intenção e despacho duráveis.

## Estados observáveis

| Observação | Contrato público | Exemplo de cenário |
|---|---|---|
| Existe e é visível | `getItem`: 200 com recurso; lista: 200 com item | Item ativo no workspace autorizado |
| Ausência confirmada | `getItem` ou `getOperation`: 404 com envelope de erro; lista: 200 com `items: []` e `next_cursor: null` | Referência inexistente ou filtro sem resultados após consulta concluída |
| Não visível | Mesmo 404 público da referência inexistente, inclusive envelope, sem identificar o motivo | Item em outro workspace sem concessão |
| Desconhecido | Erro tipado de indisponibilidade, como 503; nunca sucesso vazio ou 404 que afirme ausência | Gateway não consegue concluir consulta |
| Campo omitido, nulo ou presente | Tratamento por campo conforme schema: omitido e `null` são distintos; obrigatório anulável exige presença | Metadado opcional não fornecido versus valor explicitamente nulo |

Autenticação inválida responde 401 e falta de permissão de endpoint responde 403 antes da consulta; uma vez autorizado o endpoint, o 404 não distingue inexistência de invisibilidade. O request_id identifica a requisição, não o recurso oculto. O contrato deve explicitar para cada campo se é obrigatório, anulável e qual seu significado; não presumir que um campo ausente significa dado inexistente. Resultados de listagem e contagens não incluem registros sem acesso; escopos global, organização, workspace e compartilhamento controlado devem ter matriz de acesso explícita e negar por padrão.

## Cenários por operação

Os nomes de cenários abaixo são identificadores propostos, não fixtures já implementadas. O formato exato dos corpos e os campos de ciclo serão definidos no snapshot aprovado. Todos usam dados sintéticos e o mesmo catálogo de componentes e gateways injetáveis.

| Contrato | Cenário | Pré-condição e resultado esperado |
|---|---|---|
| `createItem` | `create.new` | Intenção válida e autorizada: 201 com `public_ref`; consulta posterior autorizada retorna a mesma referência. |
| `createItem` | `create.conflict` | Chave ou unicidade em conflito segundo o contrato: 409 tipado, sem mutação adicional. |
| `listItems` | `list.empty` | Consulta concluída no escopo sem correspondências: 200, lista vazia e cursor nulo. |
| `listItems` | `list.pages` | Mais resultados visíveis que o limite: 200 com `next_cursor`; a última página tem cursor nulo. Cursor de outro filtro ou escopo é rejeitado com 422. |
| `getItem` | `item.visible` / `item.hidden` / `item.missing` | Visível retorna 200; oculto e inexistente retornam 404 indistinguível. |
| `getItem` | `item.unknown` | Falha de consulta retorna 503 tipado, sem alegar inexistência. |
| `getOperation` | `operation.pending` / `operation.terminal` | Operação visível retorna 200 com estado conforme schema; em 2A é simulada, em 2B tem integração real. |
| `getOperation` | `operation.hidden` / `operation.missing` / `operation.unknown` | Oculta e inexistente retornam 404 indistinguível; consulta inconclusiva retorna 503. |
| Contrato de relação | `relation.visible` / `relation.hidden` / `relation.unknown` | Alvo autorizado é representado; alvo oculto segue política não reveladora declarada no contrato; falha de leitura não se torna relação ausente. |
| Ciclo de vida | `lifecycle.inactive` / `lifecycle.deleted` / `lifecycle.restored` | Declarar visibilidade por operação e permissão; após restauração o item está inativo, até comando de ativação. Não reutilizar referência. |

As regras de exclusão, restauração, dependentes e relações são comprovadas no banco real; simular esses casos em 2A não comprova invariantes persistentes. Semântica de omissão ou representação de uma relação oculta deve ser fixada no contrato de cada operação e ser indistinguível de uma relação ausente quando aplicável.

## Manifesto e composição

Manter manifesto versionado junto às fixtures, validado na inicialização dos testes. Ele referencia componentes pequenos de dados sintéticos por identidade, escopo, ciclo, relação e resultado; não replica um conjunto monolítico para cada combinação. Cada entrada identifica ID, versão de contrato, operação, cenário, perfil e volume, seed, relógio, principal e escopo sintéticos, componentes, pré-condições e expectativa de status e campos. Validar referências, consistência das relações e cobertura dos estados antes de servir o mock. Exemplo ilustrativo, não schema implementado:

```yaml
version: 1
contract: v1
profiles:
  empty: {volume: 0}
  minimal: {volume: 1}
  pagination: {volume: 3, page_limit: 2}
scenarios:
  - id: list.empty
    operation: listItems
    profile: empty
    seed: 42
    clock: '2026-01-01T00:00:00Z'
    principal: principal_workspace_a
    scope: workspace_a
    components: [workspace_a, empty_items]
    preconditions: [consulta_concluida]
    expect: {status: 200, items: [], next_cursor: null}
  - id: item.hidden
    operation: getItem
    profile: minimal
    seed: 42
    clock: '2026-01-01T00:00:00Z'
    principal: principal_workspace_a
    scope: workspace_a
    components: [workspace_a, workspace_b, item_workspace_b]
    preconditions: [sem_concessao_workspace_b]
    expect: {status: 404, error_code: not_found}
```

`item.missing` usa a mesma expectativa pública de `item.hidden`; `item.unknown` injeta indisponibilidade e espera 503. `list.pages` usa o perfil `pagination` e comprova duas páginas sem duplicatas em conjunto estável. Perfis mínimos e de paginação são exemplos funcionais; outros volumes, limites e métricas dependem de aprovação e carga verificável. Nenhum volume sintético demonstra desempenho de produção. Seeds e relógios controlados reproduzem as mesmas relações e resultados, sem compartilhar estado entre sessões; reset é restrito à própria sessão, e produção recusa mock.

## Validação e automação

Modelos Pydantic v2 compõem primitivas e componentes compartilhados de requisição, resposta, erro, paginação, operação e domínio. Validar cada fixture e exemplo tanto na entrada quanto na saída serializada, inclusive campos obrigatórios, ausentes, nulos e inválidos, antes de exportar OpenAPI. Comparar o snapshot determinístico com a versão aprovada; diferenças incompatíveis exigem versão ou decisão explícita.

Gerar automaticamente clientes Python, TypeScript e Dart a partir desse mesmo snapshot, com versões e configurações fixadas. CI regenera em ambiente controlado, compara saída normalizada com os artefatos versionados, identifica drift e compila/analisa cada cliente. Executar por cliente os cenários de recurso visível, lista vazia, 404, 503, campos opcionais/nulos e paginação contra o mock na 2A; repetir contra a API real na 2B, incluindo provas de 202 e SSE. Diferença não aprovada de contrato ou código gerado bloqueia publicação; não corrigir código gerado manualmente. Registrar comandos, versões, SHA e evidências, distinguindo T0 mock de T2 PG18 real.
