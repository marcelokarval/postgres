# Recuperação, capacidade e aceite integrado

## Purpose

Estabelecer critérios verificáveis para recuperação, capacidade e aceite integrado na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: OPS-A Recuperação verificável

A plataforma SHALL restaurar um backup e recuperar até ponto conhecido em ambiente descartável.

#### Scenario: OPS-A Aceite

- **WHEN** há marcadores sintéticos antes e depois do alvo PITR
- **THEN** o primeiro marcador está presente, o segundo ausente e RPO/RTO medidos atendem objetivos previamente escritos

#### Scenario: OPS-A Exceção

- **WHEN** um segmento requerido não está disponível
- **THEN** a prova falha sem modificar o cluster de origem

### Requirement: OPS-B Aceite de release

A plataforma SHALL vincular laudos a SHA, digest, perfil e orçamento de desempenho aprovado antes do teste.

#### Scenario: OPS-B Aceite

- **WHEN** API, SDK e worker processam o lote de referência
- **THEN** P50/P95/P99, throughput, RAM, WAL, locks, autovacuum, pool e atraso de fila ficam registrados e comparados ao orçamento

#### Scenario: OPS-B Exceção

- **WHEN** falta teste obrigatório ou uma métrica excede o limite
- **THEN** a promoção permanece bloqueada com responsável e motivo
