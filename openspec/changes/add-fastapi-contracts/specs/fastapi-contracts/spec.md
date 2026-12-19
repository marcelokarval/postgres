# FastAPI, mocks e clientes gerados

## Purpose

Estabelecer critérios verificáveis para fastapi, mocks e clientes gerados na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: API-A Contrato estável

A plataforma SHALL definir createItem, listItems, getItem e getOperation com IDs estáveis, erros tipados e paginação.

#### Scenario: API-A Aceite

- **WHEN** uma especificação aprovada gera openapi.json
- **THEN** POST /v1/items retorna 201 com public_ref e a listagem permite continuar por cursor

#### Scenario: API-A Exceção

- **WHEN** uma nova versão remove campo obrigatório ou altera operationId sem versão compatível
- **THEN** a CI falha e identifica a operação

### Requirement: API-B Mock e runtime

A plataforma SHALL usar os mesmos routers e modelos para fixture e gateway real.

#### Scenario: API-B Aceite

- **WHEN** o frontend usa o cliente contra os dois destinos
- **THEN** sucesso, vazio, paginação e conflito obedecem aos mesmos schemas e códigos

#### Scenario: API-B Exceção

- **WHEN** a configuração de produção solicita mock
- **THEN** o processo recusa iniciar

### Requirement: API-C SDKs reproduzíveis

A plataforma SHALL derivar clientes Python, TypeScript e Dart de uma única especificação aprovada.

#### Scenario: API-C Aceite

- **WHEN** duas execuções usam o mesmo snapshot e versões fixadas
- **THEN** os SDKs compilam e fazem uma consulta com cursor sem alterações manuais

#### Scenario: API-C Exceção

- **WHEN** um gerador quebra a referência pública ou o formato de erro
- **THEN** a suíte indica cliente, operação e campo

### Requirement: BR-ROUTES Estabilizar operações v1

A plataforma SHALL estabilizar operações v1.

Origem `API-01` · requisito `API-A` · nível T0.

#### Scenario: BR-ROUTES-OK Aceite

- **WHEN** POST /v1/items cria e GET /v1/items/{public_ref} consulta
- **THEN** createItem devolve 201 e getItem retorna o mesmo public_ref com 200

#### Scenario: BR-ROUTES-EX Exceção

- **WHEN** um diff elimina campo obrigatório ou troca operationId
- **THEN** reprovar publicação incompatível

### Requirement: BR-PAGE Paginar com ordenação total

A plataforma SHALL paginar com ordenação total.

Origem `API-01` · requisito `API-A` · nível T0.

#### Scenario: BR-PAGE-OK Aceite

- **WHEN** listItems recebe filtro de status, limite e cursor
- **THEN** retornar ordem estável por created_at e id com cursor opaco e fim nulo

#### Scenario: BR-PAGE-EX Exceção

- **WHEN** cursor pertence a outra ordenação, filtro ou tenant
- **THEN** recusar com 422 sem misturar resultados

### Requirement: BR-IDEM Definir identidade de comando

A plataforma SHALL definir identidade de comando.

Origem `API-01` · requisito `API-A` · nível T0.

#### Scenario: BR-IDEM-OK Aceite

- **WHEN** o mesmo tenant repete POST com Idempotency-Key e corpo equivalente
- **THEN** reproduzir status, identidade e resposta originais

#### Scenario: BR-IDEM-EX Exceção

- **WHEN** a chave é repetida com corpo diferente
- **THEN** retornar 409 sem alterar a entidade

### Requirement: BR-ERROR Padronizar erros HTTP

A plataforma SHALL padronizar erros HTTP.

Origem `API-01` · requisito `API-A` · nível T0.

#### Scenario: BR-ERROR-OK Aceite

- **WHEN** uma constraint pública mapeada gera SQLSTATE 23505
- **THEN** devolver 409 com code, message e request_id públicos

#### Scenario: BR-ERROR-EX Exceção

- **WHEN** ocorre erro interno sem mapeamento
- **THEN** devolver 500 sanitizado sem SQL ou detalhes internos

### Requirement: BR-ASYNC Expor operações longas

A plataforma SHALL expor operações longas.

Origem `API-01` · requisito `API-A` · nível T0.

#### Scenario: BR-ASYNC-OK Aceite

- **WHEN** POST /v1/items/{public_ref}/enrich confirma o pedido
- **THEN** retornar 202 e Location para getOperation em GET /v1/operations/{id}

#### Scenario: BR-ASYNC-EX Exceção

- **WHEN** o ID não existe no tenant
- **THEN** retornar 404 sem revelar o proprietário

### Requirement: BR-AUTH Validar identidade antes do gateway

A plataforma SHALL validar identidade antes do gateway.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-AUTH-OK Aceite

- **WHEN** a identidade possui permissão de comando
- **THEN** derivar contexto de claims validadas e propagar request_id

#### Scenario: BR-AUTH-EX Exceção

- **WHEN** falta identidade válida ou falta permissão de endpoint
- **THEN** retornar respectivamente 401 ou 403 sem executar SQL de negócio

### Requirement: BR-UOW Controlar unidade transacional

A plataforma SHALL controlar unidade transacional.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-UOW-OK Aceite

- **WHEN** o lifespan fornece conexão do pool ao serviço
- **THEN** aplicar contexto e comando na mesma conexão e confirmar antes do sucesso

#### Scenario: BR-UOW-EX Exceção

- **WHEN** a consulta é cancelada ou expira
- **THEN** reverter, devolver conexão limpa e emitir erro controlado se houver cliente

### Requirement: BR-MOCK Isolar cenários de frontend

A plataforma SHALL isolar cenários de frontend.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-MOCK-OK Aceite

- **WHEN** duas sessões usam fixtures com seed idêntico
- **THEN** alterações e reset de uma não interferem na outra

#### Scenario: BR-MOCK-EX Exceção

- **WHEN** o modo produção recebe configuração de mock
- **THEN** abortar inicialização sem montar rotas simuladas

### Requirement: BR-PARITY Preservar semântica de resposta

A plataforma SHALL preservar semântica de resposta.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-PARITY-OK Aceite

- **WHEN** a mesma sequência de criação, vazio e paginação roda em mock e PG18
- **THEN** comparar código, campos e efeitos observáveis normalizando IDs e relógio

#### Scenario: BR-PARITY-EX Exceção

- **WHEN** mock de atraso, timeout ou erro produz envelope divergente
- **THEN** falhar suíte informando cenário e campo

### Requirement: BR-MODULE Separar transporte e persistência

A plataforma SHALL separar transporte e persistência.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-MODULE-OK Aceite

- **WHEN** o router recebe gateway substituível por dependência
- **THEN** o mesmo serviço opera em ambos sem duplicar modelos públicos

#### Scenario: BR-MODULE-EX Exceção

- **WHEN** um adapter tenta aplicar DDL no startup
- **THEN** reprovar o teste de fronteira e delegar ao instalador

### Requirement: BR-PYSDK Gerar cliente Python tipado

A plataforma SHALL gerar cliente Python tipado.

Origem `API-01` · requisito `API-C` · nível T0.

#### Scenario: BR-PYSDK-OK Aceite

- **WHEN** o cliente gerado desserializa public_ref e timestamp
- **THEN** preservar prefixo, UUID e fuso no round-trip

#### Scenario: BR-PYSDK-EX Exceção

- **WHEN** o servidor devolve 422
- **THEN** expor problema tipado com campos e request_id

### Requirement: BR-TSSDK Gerar cliente TypeScript

A plataforma SHALL gerar cliente TypeScript.

Origem `API-01` · requisito `API-C` · nível T0.

#### Scenario: BR-TSSDK-OK Aceite

- **WHEN** o consumidor compila com strict e segue next_cursor
- **THEN** obter página seguinte sem cast manual

#### Scenario: BR-TSSDK-EX Exceção

- **WHEN** o contrato omite campo obrigatório
- **THEN** falhar compilação ou verificação de contrato

### Requirement: BR-DARTSDK Gerar cliente Dart

A plataforma SHALL gerar cliente Dart.

Origem `API-01` · requisito `API-C` · nível T0.

#### Scenario: BR-DARTSDK-OK Aceite

- **WHEN** analyzer e teste de getOperation usam o mesmo snapshot
- **THEN** preservar campos opcionais e status terminal

#### Scenario: BR-DARTSDK-EX Exceção

- **WHEN** uma enumeração não é suportada
- **THEN** sinalizar erro de contrato identificável sem inventar sucesso

### Requirement: BR-GEN Reproduzir geração dos três SDKs

A plataforma SHALL reproduzir geração dos três SDKs.

Origem `API-01` · requisito `API-C` · nível T0.

#### Scenario: BR-GEN-OK Aceite

- **WHEN** duas builds usam pins e snapshot iguais
- **THEN** comparar árvore gerada normalizada e executar smoke mock e real por cliente

#### Scenario: BR-GEN-EX Exceção

- **WHEN** um arquivo foi corrigido à mão
- **THEN** detectar drift e bloquear publicação

### Requirement: BR-STREAM Retomar stream HTTP

A plataforma SHALL retomar stream HTTP.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-STREAM-OK Aceite

- **WHEN** um cliente SSE autorizado reconecta com Last-Event-ID válido
- **THEN** retomar após a posição persistida e suprimir duplicatas por evento

#### Scenario: BR-STREAM-EX Exceção

- **WHEN** cursor está fora da retenção
- **THEN** informar necessidade de novo snapshot antes de abrir stream

### Requirement: BR-LIMIT Limitar taxa por escopo

A plataforma SHALL limitar taxa por escopo.

Origem `API-01` · requisito `API-B` · nível T2.

#### Scenario: BR-LIMIT-OK Aceite

- **WHEN** o cliente atinge exatamente a cota do perfil
- **THEN** processar até o limite sem consumir cota de outro tenant

#### Scenario: BR-LIMIT-EX Exceção

- **WHEN** chega nova operação antes da renovação
- **THEN** responder 429 com Retry-After sem executar comando
