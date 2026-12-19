# Governança e ponto de partida

## Purpose

Estabelecer critérios verificáveis para governança e ponto de partida na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: GOV-01 Autoridade documental

A plataforma SHALL vincular cada capacidade a fonte, responsável, estado e evidência verificável.

#### Scenario: GOV-01 Aceite

- **WHEN** uma IA entra por qualquer um dos cinco documentos
- **THEN** encontra o mesmo plano e distingue RC local, base e experimentos Prop4You

#### Scenario: GOV-01 Exceção

- **WHEN** um link interno some ou o estado accepted não tem evidência
- **THEN** o verificador falha citando caminho e campo

### Requirement: GOV-02 Baseline reproduzível

A plataforma SHALL registrar commit, digest, versões e limites das verificações sem promover resultados históricos.

#### Scenario: GOV-02 Aceite

- **WHEN** o laboratório está disponível
- **THEN** o inventário separa binários, extensões criadas, preload e funções exercitadas

#### Scenario: GOV-02 Exceção

- **WHEN** não existe runner para uma prova
- **THEN** o relatório registra BLOCKED com motivo e mantém a prova aberta

### Requirement: GOV-03 Orientação para agentes

A plataforma SHALL fornecer roteiros e templates portáveis por frente com verificação antes de alterar arquivos.

#### Scenario: GOV-03 Aceite

- **WHEN** um agente inicia uma nova função SQL
- **THEN** encontra exemplo, checklist, teste e regra de migration incremental

#### Scenario: GOV-03 Exceção

- **WHEN** dois agentes reivindicam o mesmo arquivo
- **THEN** a segunda tarefa fica aguardando divisão explícita de escopo
