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

### Requirement: BR-ISOLATE Isolar diretórios e portas

A plataforma SHALL isolar diretórios e portas.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

#### Scenario: BR-ISOLATE-OK Aceite

- **WHEN** dois worktrees usam o mesmo seed
- **THEN** recursos são distintos e contagens iniciais idênticas

#### Scenario: BR-ISOLATE-EX Exceção

- **WHEN** um teardown tenta usar caminho sem marcador de posse
- **THEN** recusar sem tocar no outro laboratório

### Requirement: BR-SEED Recriar fixtures

A plataforma SHALL recriar fixtures.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

#### Scenario: BR-SEED-OK Aceite

- **WHEN** um snapshot corresponde à versão e hash do manifesto
- **THEN** restaurar dados sintéticos em nova base e comparar contagens

#### Scenario: BR-SEED-EX Exceção

- **WHEN** snapshot usa manifesto anterior
- **THEN** descartar a cópia incompatível e reconstruir a partir de seed

### Requirement: BR-SOCKET Verificar driver Psycopg

A plataforma SHALL verificar driver Psycopg.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

#### Scenario: BR-SOCKET-OK Aceite

- **WHEN** um cliente via socket grava UUID, JSONB e timestamptz
- **THEN** comparar valores após commit e rollback

#### Scenario: BR-SOCKET-EX Exceção

- **WHEN** o driver não suporta operação requerida
- **THEN** registrar incompatibilidade e redirecionar prova a T2

### Requirement: BR-CAP Classificar recursos por runtime

A plataforma SHALL classificar recursos por runtime.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

#### Scenario: BR-CAP-OK Aceite

- **WHEN** as sondas consultam UUIDv7, PGMQ, PostGIS, cron, net, RLS e preloads
- **THEN** registrar versão e SUPPORTED, REQUIRES_PG18, NOT_NEEDED ou UNVERIFIED por recurso

#### Scenario: BR-CAP-EX Exceção

- **WHEN** o plugin está instalado mas falha na operação
- **THEN** não conceder SUPPORTED

### Requirement: BR-DIFF Comparar o mesmo DDL

A plataforma SHALL comparar o mesmo DDL.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

#### Scenario: BR-DIFF-OK Aceite

- **WHEN** T1 e T2 aplicam manifesto elegível e fixtures idênticas
- **THEN** comparar valores normalizados e classes de erro

#### Scenario: BR-DIFF-EX Exceção

- **WHEN** um resultado diverge
- **THEN** mostrar fixture, runtime e diferença, impedindo aceite automático

### Requirement: BR-PROMOTE Reservar provas reais

A plataforma SHALL reservar provas reais.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

#### Scenario: BR-PROMOTE-OK Aceite

- **WHEN** o teste envolve locks, workers, restore, I/O ou sessões simultâneas
- **THEN** exigir execução na imagem PG18 por digest

#### Scenario: BR-PROMOTE-EX Exceção

- **WHEN** somente resultados multiplexados PGlite existem
- **THEN** manter BLOCKED até evidência T2
