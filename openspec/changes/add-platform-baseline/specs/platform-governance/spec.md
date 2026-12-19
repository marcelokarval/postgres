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

### Requirement: BR-MAP Manter catálogo canônico

A plataforma SHALL manter catálogo canônico.

Origem `AI-01` · requisito `GOV-01` · nível T0.

#### Scenario: BR-MAP-OK Aceite

- **WHEN** o índice é regenerado
- **THEN** os cinco documentos de entrada apontam ao mesmo estado e SHA

#### Scenario: BR-MAP-EX Exceção

- **WHEN** um link interno quebra ou uma prova fica órfã
- **THEN** falhar com caminho e identificador

### Requirement: BR-ADR Fixar fronteiras arquiteturais

A plataforma SHALL fixar fronteiras arquiteturais.

Origem `AI-01` · requisito `GOV-01` · nível T0.

#### Scenario: BR-ADR-OK Aceite

- **WHEN** um agente cria um módulo
- **THEN** localizar decisão de instância única, ownership SQL e contrato HTTP

#### Scenario: BR-ADR-EX Exceção

- **WHEN** o projeto propõe FDW ou segundo cluster
- **THEN** manter fora desta fase até ADR e métrica

### Requirement: BR-BASELINE Distinguir evidência histórica

A plataforma SHALL distinguir evidência histórica.

Origem `AI-01` · requisito `GOV-02` · nível T0.

#### Scenario: BR-BASELINE-OK Aceite

- **WHEN** o relatório registra RC1 local
- **THEN** mostrar escopo e versão separados do último commit

#### Scenario: BR-BASELINE-EX Exceção

- **WHEN** alguém atribui PASS histórico a outra imagem
- **THEN** rejeitar a promoção por divergência de digest

### Requirement: BR-TRACE Manter cobertura verificável

A plataforma SHALL manter cobertura verificável.

Origem `AI-01` · requisito `GOV-02` · nível T0.

#### Scenario: BR-TRACE-OK Aceite

- **WHEN** uma mudança liga origem, regra, cenários e tarefa
- **THEN** a matriz aponta o arquivo e IDs de teste planejados

#### Scenario: BR-TRACE-EX Exceção

- **WHEN** algum vínculo é removido ou repetido
- **THEN** falhar na verificação antes da implementação

### Requirement: BR-READY Definir prontidão de tarefa

A plataforma SHALL definir prontidão de tarefa.

Origem `AI-01` · requisito `GOV-03` · nível T0.

#### Scenario: BR-READY-OK Aceite

- **WHEN** um agente seleciona trabalho
- **THEN** identificar escopo, dependências, owner, aceite, prova e arquivos reservados

#### Scenario: BR-READY-EX Exceção

- **WHEN** há conflito de escrita entre sessões
- **THEN** serializar ou dividir o trabalho antes de editar

### Requirement: BR-GUIDE Publicar instruções portáveis

A plataforma SHALL publicar instruções portáveis.

Origem `AI-01` · requisito `GOV-03` · nível T0.

#### Scenario: BR-GUIDE-OK Aceite

- **WHEN** um clone limpo inicia pelo AGENTS.md
- **THEN** encontrar guias de design SQL, review, migrations, filas, API, performance e laboratórios com exemplos

#### Scenario: BR-GUIDE-EX Exceção

- **WHEN** um template cita comando indisponível
- **THEN** declarar pré-requisito e corrigir exemplo antes da publicação

### Requirement: BR-DONE Exigir evidência independente

A plataforma SHALL exigir evidência independente.

Origem `AI-01` · requisito `GOV-03` · nível T0.

#### Scenario: BR-DONE-OK Aceite

- **WHEN** o autor encerra uma regra
- **THEN** vincular teste, revisão, SHA, documentação e resultado dos dois cenários

#### Scenario: BR-DONE-EX Exceção

- **WHEN** um cenário obrigatório está BLOCKED ou falta revisão
- **THEN** manter tarefa de aceite aberta e impedir archive

### Requirement: BR-NAMING Validar nomes de artefatos

A plataforma SHALL validar nomes de artefatos.

Origem `AI-01` · requisito `GOV-03` · nível T0.

#### Scenario: BR-NAMING-OK Aceite

- **WHEN** um agente propõe novo DDL
- **THEN** exigir prefixo numérico único de quatro dígitos e nome snake_case por pacote

#### Scenario: BR-NAMING-EX Exceção

- **WHEN** o número já foi reservado em outra entrega
- **THEN** interromper integração até reordenar as migrations ainda inéditas

### Requirement: BR-REVIEW Separar autoria e revisão

A plataforma SHALL separar autoria e revisão.

Origem `AI-01` · requisito `GOV-03` · nível T0.

#### Scenario: BR-REVIEW-OK Aceite

- **WHEN** um revisor independente confronta diff, regra e evidência
- **THEN** registrar parecer por cenário com commit e ação corretiva quando necessária

#### Scenario: BR-REVIEW-EX Exceção

- **WHEN** a evidência passou antes de uma alteração posterior relevante
- **THEN** invalidar aceite anterior e repetir testes afetados
