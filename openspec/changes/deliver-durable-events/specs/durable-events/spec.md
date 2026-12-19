# Outbox, PGMQ e workflows

## Purpose

Estabelecer critérios verificáveis para outbox, pgmq e workflows na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: EVT-A Publicação transacional

A plataforma SHALL persistir domínio, auditoria, evento e mensagem obrigatória em um único commit.

#### Scenario: EVT-A Aceite

- **WHEN** a operação termina com sucesso
- **THEN** o 202 referencia uma operação consultável e apenas uma tarefa por destino

#### Scenario: EVT-A Exceção

- **WHEN** o envio à fila falha ou PGMQ é incompatível
- **THEN** nenhuma alteração parcial é confirmada

### Requirement: EVT-B Replay por consumidor

A plataforma SHALL reconciliar deliveries duráveis por destino após desconexão ou commits fora de ordem.

#### Scenario: EVT-B Aceite

- **WHEN** B confirma antes de A e o listener reinicia
- **THEN** ambos os eventos chegam ao assinante autorizado e duplicatas são reconhecidas

#### Scenario: EVT-B Exceção

- **WHEN** um destino está atrasado ou perde autorização
- **THEN** a limpeza preserva pendências válidas e o destino revogado deixa de receber dados

### Requirement: QUE-A Retentativas limitadas

A plataforma SHALL reservar com VT, renovar durante trabalho longo e aplicar backoff limitado e DLQ.

#### Scenario: QUE-A Aceite

- **WHEN** o worker cai depois de um efeito externo
- **THEN** a nova tentativa usa a mesma chave e reconcilia o resultado antes de repetir

#### Scenario: QUE-A Exceção

- **WHEN** o erro é permanente ou esgotou max_attempts
- **THEN** DLQ e diagnóstico ficam registrados antes da remoção da mensagem original

### Requirement: WF-A Integrações assíncronas

A plataforma SHALL correlacionar aceite e conclusão de Activepieces e n8n e programar reconciliação idempotente.

#### Scenario: WF-A Aceite

- **WHEN** um workflow retorna execution_id
- **THEN** a operação continua pendente até callback autenticado ou reconciliação

#### Scenario: WF-A Exceção

- **WHEN** o callback chega duas vezes ou fora de ordem
- **THEN** o estado terminal não regride e há uma única conclusão
