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

### Requirement: BR-PLAN Resolver o grafo de pacotes

A plataforma SHALL resolver o grafo de pacotes.

Origem `DDL-01` · requisito `DDL-A` · nível T0.

#### Scenario: BR-PLAN-OK Aceite

- **WHEN** dois pacotes têm o mesmo basename e IDs distintos
- **THEN** listar ambos em ordem topológica estável sem conexão no dry-run

#### Scenario: BR-PLAN-EX Exceção

- **WHEN** há ciclo ou dependência desconhecida
- **THEN** abortar com a cadeia de dependências

### Requirement: BR-DRIFT Preservar migrations instaladas

A plataforma SHALL preservar migrations instaladas.

Origem `DDL-01` · requisito `DDL-A` · nível T0.

#### Scenario: BR-DRIFT-OK Aceite

- **WHEN** um banco legado reconhece o mesmo pacote e checksum
- **THEN** mapear ID histórico e ignorar arquivo já aplicado

#### Scenario: BR-DRIFT-EX Exceção

- **WHEN** um arquivo aplicado mudou ou a origem é ambígua
- **THEN** recusar o plano inteiro antes de aplicar pendências

### Requirement: BR-LOCK Serializar instaladores concorrentes

A plataforma SHALL serializar instaladores concorrentes.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

#### Scenario: BR-LOCK-OK Aceite

- **WHEN** dois processos disputam a mesma revisão
- **THEN** o segundo revalida o ledger após o lock e ignora o commit anterior

#### Scenario: BR-LOCK-EX Exceção

- **WHEN** o lock excede o prazo configurado
- **THEN** retornar erro recuperável sem executar a revisão

### Requirement: BR-ATOM Confirmar DDL e ledger juntos

A plataforma SHALL confirmar DDL e ledger juntos.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

#### Scenario: BR-ATOM-OK Aceite

- **WHEN** a transação confirma um arquivo
- **THEN** objetos e checksum aparecem no mesmo commit

#### Scenario: BR-ATOM-EX Exceção

- **WHEN** a gravação do ledger falha
- **THEN** desfazer os objetos da tentativa e permitir reaplicação

### Requirement: BR-RESUME Isolar operações não transacionais

A plataforma SHALL isolar operações não transacionais.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

#### Scenario: BR-RESUME-OK Aceite

- **WHEN** um índice concorrente já existe e está válido
- **THEN** verificar definição antes de confirmar retomada

#### Scenario: BR-RESUME-EX Exceção

- **WHEN** a operação deixou índice inválido
- **THEN** bloquear o próximo passo e registrar recuperação específica

### Requirement: BR-RESET Exigir posse do laboratório

A plataforma SHALL exigir posse do laboratório.

Origem `DIST-08` · requisito `DDL-C` · nível T2.

#### Scenario: BR-RESET-OK Aceite

- **WHEN** o ID da tarefa coincide com marcador e alvo descartável
- **THEN** limpar somente recursos da tarefa após opção explícita

#### Scenario: BR-RESET-EX Exceção

- **WHEN** o marcador falta ou aponta para banco compartilhado
- **THEN** abortar antes de terminar sessões

### Requirement: BR-REAPPLY Verificar manifesto integral

A plataforma SHALL verificar manifesto integral.

Origem `DIST-08` · requisito `DDL-C` · nível T2.

#### Scenario: BR-REAPPLY-OK Aceite

- **WHEN** uma nova migration eleva o total de dez para onze
- **THEN** o segundo apply executa zero alterações e confirma os onze hashes

#### Scenario: BR-REAPPLY-EX Exceção

- **WHEN** a contagem confere mas um nome diverge
- **THEN** falhar indicando o arquivo ausente
