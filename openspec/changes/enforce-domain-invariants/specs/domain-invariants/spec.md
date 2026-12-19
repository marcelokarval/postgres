# Invariantes transacionais e isolamento

## Purpose

Estabelecer critérios verificáveis para invariantes transacionais e isolamento na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DOM-A Identidade e autoria

A plataforma SHALL validar referências canônicas prefixo + UUIDv7 e atribuir a última mudança ao ator atual.

#### Scenario: DOM-A Aceite

- **WHEN** A cria e B atualiza com a versão vigente
- **THEN** criador permanece A, último ator é B e a versão avança uma vez

#### Scenario: DOM-A Exceção

- **WHEN** a versão é obsoleta ou o prefixo está inativo
- **THEN** a operação retorna erro de domínio estável sem mutação

### Requirement: DOM-B Contexto e isolamento

A plataforma SHALL estabelecer papel e contexto transacional derivados da identidade validada.

#### Scenario: DOM-B Aceite

- **WHEN** a mesma conexão atende tenants diferentes após commit e rollback
- **THEN** cada consulta e auditoria observa somente seu contexto

#### Scenario: DOM-B Exceção

- **WHEN** falta identidade exigida ou a entidade pertence a outro tenant
- **THEN** o papel da aplicação não retorna nem modifica a linha

### Requirement: DOM-C Qualidade de dados

A plataforma SHALL validar JSONB por versão, tipo, tamanho e campos obrigatórios e explicitar país na normalização.

#### Scenario: DOM-C Aceite

- **WHEN** payload válido e telefone BR, US ou ES são recebidos
- **THEN** a versão e o resultado esperado para cada país são reproduzíveis

#### Scenario: DOM-C Exceção

- **WHEN** promotion_gates está ausente, nulo, inválido ou incompleto
- **THEN** o registro é recusado com erro identificável

### Requirement: DOM-D Projeções e trilha

A plataforma SHALL preservar linhagem e autorização da ingestão à projeção.

#### Scenario: DOM-D Aceite

- **WHEN** um DTO já publicado é reprocessado
- **THEN** o grupo operacional mantém identidade e origem sem duplicação

#### Scenario: DOM-D Exceção

- **WHEN** a revisão ou dependência obrigatória está pendente
- **THEN** a promoção fica bloqueada e deixa motivo auditável
