# ADR 0002 — Autoridade SQL e contrato HTTP

Estado aceito como fronteira arquitetural. Responsável pela manutenção é Coordenação, com Banco de dados e API responsáveis por suas implementações. A [decisão D02](../../../openspec/coverage/decisions.md) e o [plano OpenSpec](../../../openspec/README.md) são as fontes desta decisão.

## Decisão

OpenSpec descreve o comportamento esperado. PostgreSQL e os pacotes DDL são autoridade sobre estado e invariantes persistentes. OpenAPI governa o contrato HTTP. FastAPI é responsável por identidade validada, transporte e unidade de trabalho na arquitetura proposta. Workers executam efeitos, workflows orquestram e SDKs e mocks consomem contratos. Nenhum deles substitui a autoridade persistente do banco.

A fachada `api` expõe ações e projeções controladas. As regras de negócio não devem migrar para um gateway, framework ou tabela pública exposta por padrão. A [regra soft-DDD](../../database-centric-soft-ddd-rule.md) explica a organização dos domínios.

## Consequências

A prova privada local de PostgREST, JWT e RLS da RC não constitui implementação nem aceite da FastAPI proposta. O plano separa contrato e mock da integração real. Evidência de contrato não comprova execução no PostgreSQL ou integração HTTP real.
