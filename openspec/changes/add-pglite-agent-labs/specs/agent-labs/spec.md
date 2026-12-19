# PGlite por tarefa e paridade com PG18

## Purpose

Estabelecer critérios verificáveis para pglite por tarefa e paridade com pg18 na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: LAB-A Worktrees isolados

A plataforma SHALL fornecer init, seed, test e teardown restritos ao recurso da tarefa.

#### Scenario: LAB-A Aceite

- **WHEN** dois agentes executam simultaneamente
- **THEN** podem criar o mesmo identificador em bases distintas e limpar apenas a própria

#### Scenario: LAB-A Exceção

- **WHEN** o diretório está fora do workspace da tarefa ou sem marcador
- **THEN** o processo recusa limpar

### Requirement: LAB-B Matriz de paridade

A plataforma SHALL classificar suporte por teste e reportar versão do engine e das extensões.

#### Scenario: LAB-B Aceite

- **WHEN** uma função é elegível em T1 e T2
- **THEN** os resultados normalizados coincidem ou a divergência é registrada

#### Scenario: LAB-B Exceção

- **WHEN** um teste obrigatório exige extensão indisponível em T1
- **THEN** ele fica REQUIRES_PG18 e o aceite aguarda T2
