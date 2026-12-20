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
- **THEN** os resultados normalizados coincidem ou diferença ambiental é registrada para prova T2; divergência semântica obrigatória bloqueia

#### Scenario: LAB-B Exceção

- **WHEN** um teste obrigatório exige extensão indisponível em T1
- **THEN** ele fica REQUIRES_PG18 e o aceite aguarda T2

### Requirement: BR-ISOLATE Isolar diretórios e portas

A plataforma SHALL cumprir a seguinte regra. Laboratório rápido usa recurso exclusivo por worktree e tarefa, marker, porta e diretório; teardown só do recurso possuído.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

Decisões ratificadas: D14.

#### Scenario: BR-ISOLATE-OK Aceite

- **WHEN** dois worktrees usam o mesmo seed
- **THEN** recursos são distintos e contagens iniciais idênticas

#### Scenario: BR-ISOLATE-EX Exceção

- **WHEN** um teardown tenta usar caminho sem marcador de posse
- **THEN** recusar sem tocar no outro laboratório

### Requirement: BR-SEED Recriar fixtures

A plataforma SHALL cumprir a seguinte regra. Fixar fixtures sintéticas, manifesto, engine e hash; snapshots incompatíveis são descartados e recriados de seed.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

Decisões ratificadas: D14.

#### Scenario: BR-SEED-OK Aceite

- **WHEN** um snapshot corresponde à versão e hash do manifesto
- **THEN** restaurar dados sintéticos em nova base e comparar contagens

#### Scenario: BR-SEED-EX Exceção

- **WHEN** snapshot usa manifesto anterior
- **THEN** descartar a cópia incompatível e reconstruir a partir de seed

### Requirement: BR-SOCKET Verificar driver Psycopg

A plataforma SHALL cumprir a seguinte regra. Provar prepare/bind, round-trip, parâmetros, transação, erro e cancelamento com Psycopg; incompatibilidade remete teste a T2.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

Decisões ratificadas: D14.

#### Scenario: BR-SOCKET-OK Aceite

- **WHEN** um cliente via socket grava UUID, JSONB e timestamptz
- **THEN** comparar valores após commit e rollback

#### Scenario: BR-SOCKET-EX Exceção

- **WHEN** o driver não suporta operação requerida
- **THEN** registrar incompatibilidade e redirecionar prova a T2

### Requirement: BR-CAP Classificar recursos por runtime

A plataforma SHALL cumprir a seguinte regra. Classificar suporte por teste e versão em SUPPORTED, REQUIRES_PG18, NOT_NEEDED ou UNVERIFIED; suporte parcial não promove capacidade.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

Decisões ratificadas: D14, D15.

#### Scenario: BR-CAP-OK Aceite

- **WHEN** sondas por teste executam no runtime e versão declarada
- **THEN** registrar SUPPORTED para prova aprovada, demais estados explicitamente

#### Scenario: BR-CAP-EX Exceção

- **WHEN** plugin instalado falha operação ou só suporta parte
- **THEN** não declarar SUPPORTED para capacidade exigida e remeter prova a T2

### Requirement: BR-DIFF Comparar o mesmo DDL

A plataforma SHALL cumprir a seguinte regra. Comparar DDL elegível e fixtures iguais; divergência semântica obrigatória bloqueia, diferença ambiental documentada remete prova a T2.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

Decisões ratificadas: D14.

#### Scenario: BR-DIFF-OK Aceite

- **WHEN** T1 e T2 aplicam DDL elegível e fixtures idênticas
- **THEN** comparar valores e classes de erro, registrar diferenças ambientais não semânticas

#### Scenario: BR-DIFF-EX Exceção

- **WHEN** resultado obrigatório diverge semanticamente
- **THEN** bloquear aceite sem alterar SQL de produção para mascarar divergência

### Requirement: BR-PROMOTE Reservar provas reais

A plataforma SHALL cumprir a seguinte regra. Locks, concorrência, workers, restore, I/O e desempenho real exigem PG18 por digest; multiplexação PGlite não comprova.

Origem `DEV-01` · requisito `LAB-B` · nível T2.

Decisões ratificadas: D14.

#### Scenario: BR-PROMOTE-OK Aceite

- **WHEN** o teste envolve locks, workers, restore, I/O ou sessões simultâneas
- **THEN** exigir execução na imagem PG18 por digest

#### Scenario: BR-PROMOTE-EX Exceção

- **WHEN** somente resultados multiplexados PGlite existem
- **THEN** manter BLOCKED até evidência T2
### Requirement: BR-LABEARLY Antecipar laboratório rápido

A plataforma SHALL cumprir a seguinte regra. Após governança, init/seed e T1 elegíveis podem avançar em paralelo com Wave 1; aceite de paridade completa continua dependente de DDL e imagem.

Origem `DEV-01` · requisito `LAB-A` · nível T1.

Decisões ratificadas: D14, D01.

#### Scenario: BR-LABEARLY-OK Aceite

- **WHEN** agente começa função SQL elegível enquanto imagem está em construção
- **THEN** executa fixture T1 e registra nível

#### Scenario: BR-LABEARLY-EX Exceção

- **WHEN** prova depende de concorrência PG18
- **THEN** manter T2 aberto sem promover T1
