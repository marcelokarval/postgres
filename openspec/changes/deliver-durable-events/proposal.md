# Outbox, PGMQ e workflows

## Why

O laboratório usa private.event_outbox com bigserial. A base usa realtime.event_outbox com UUIDv7 e ACK por consumidor. SourceHub persiste intenção de enriquecimento. O instalador de extensões é best-effort.

## What Changes

- EVT-A · Publicação transacional — persistir domínio, auditoria, evento e mensagem obrigatória em um único commit.
- EVT-B · Replay por consumidor — reconciliar deliveries duráveis por destino após desconexão ou commits fora de ordem.
- QUE-A · Retentativas limitadas — reservar com VT, renovar durante trabalho longo e aplicar backoff limitado e DLQ.
- WF-A · Integrações assíncronas — correlacionar aceite e conclusão de Activepieces e n8n e programar reconciliação idempotente.

## Capabilities

### New Capabilities

- `durable-events`: Outbox, PGMQ e workflows.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

database/ddl/jobs/, database/ddl/projects/prop4you/sourcehub/ migrations novas, examples/workers/, examples/workflows/, docker/pg18-postgrest-rls/realtime/, tests/events/.

Auditoria EVT-01..03, QUE-01..04, WF-01 · Wave 3 · Assíncrono. Consulte [design](design.md) e [tarefas](tasks.md).
