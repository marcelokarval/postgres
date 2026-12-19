# Distribuição PG18 e orçamento de recursos

## Purpose

Estabelecer critérios verificáveis para distribuição pg18 e orçamento de recursos na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DIST-A Release verificável

A plataforma SHALL produzir builds fixados por origem e declarar versões reais das extensões.

#### Scenario: DIST-A Aceite

- **WHEN** build limpo da minor escolhida termina
- **THEN** slim e full informam versão, hashes, SBOM e resultado da matriz de paridade incluindo UUIDv7 e PGMQ

#### Scenario: DIST-A Exceção

- **WHEN** falta artefato obrigatório ou há mais de uma biblioteca candidata
- **THEN** o build falha com o nome do artefato

### Requirement: DIST-B Perfil Swarm

A plataforma SHALL validar orçamento de RAM, conexões, logs e referência imutável antes da promoção.

#### Scenario: DIST-B Aceite

- **WHEN** o perfil de desenvolvimento inicia sob o limite declarado
- **THEN** healthcheck e carga representativa passam com margem de memória documentada, sem OOM

#### Scenario: DIST-B Exceção

- **WHEN** shared_buffers iguala ou excede o limite ou release usa tag mutável
- **THEN** a validação reprova o perfil

### Requirement: DIST-C CI por impacto

A plataforma SHALL executar verificações conforme caminhos e tornar omissões explícitas.

#### Scenario: DIST-C Aceite

- **WHEN** uma alteração afeta DDL, provas, scripts ou bridge
- **THEN** o workflow inclui testes correspondentes, SHA, versão e logs sanitizados

#### Scenario: DIST-C Exceção

- **WHEN** um passo obrigatório foi omitido
- **THEN** o job de promoção recusa o relatório incompleto
