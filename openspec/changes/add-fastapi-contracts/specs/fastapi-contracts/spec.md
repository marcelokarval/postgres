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
