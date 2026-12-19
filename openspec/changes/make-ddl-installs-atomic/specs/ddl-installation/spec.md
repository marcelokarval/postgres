# Instalação atômica e laboratório isolado

## Purpose

Estabelecer critérios verificáveis para instalação atômica e laboratório isolado na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DDL-A Plano determinístico

A plataforma SHALL resolver IDs estáveis, dependências, ordem e checksum antes da execução.

#### Scenario: DDL-A Aceite

- **WHEN** duas pastas homônimas têm IDs diferentes
- **THEN** dry-run lista arquivos qualificados em ordem estável sem abrir conexão

#### Scenario: DDL-A Exceção

- **WHEN** há ciclo, drift, schema de tracking incompatível ou colisão de ID
- **THEN** o plano aborta antes do primeiro DDL mutante

### Requirement: DDL-B Commit consistente

A plataforma SHALL garantir atomicidade de cada arquivo e seu estado aplicado no mesmo backend SQL.

#### Scenario: DDL-B Aceite

- **WHEN** dois instaladores aplicam a mesma revisão
- **THEN** há um efeito e uma linha aplicada por arquivo

#### Scenario: DDL-B Exceção

- **WHEN** ocorre falha antes da confirmação ou indisponibilidade de tracking
- **THEN** o mesmo arquivo não fica aplicado sem registro e a retomada converge

### Requirement: DDL-C Laboratórios descartáveis

A plataforma SHALL limitar reset a recursos de laboratório identificados e exclusivos da tarefa.

#### Scenario: DDL-C Aceite

- **WHEN** dois worktrees executam provas
- **THEN** cada um usa base e diretório próprios e compara migrations ao manifesto

#### Scenario: DDL-C Exceção

- **WHEN** o destino é compartilhado, ambíguo ou sem marcador de laboratório
- **THEN** a prova aborta antes de encerrar sessões ou remover dados
