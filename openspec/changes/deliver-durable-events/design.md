# Outbox, PGMQ e workflows

## Context

Wave 3 · Assíncrono · EVT-01..03, QUE-01..04, WF-01. Dependências de integração — harden-pg18-distribution, DDL/invariantes e marco 2A (contrato, mock e SDK). A prova de runtime desta mudança usa harness SQL/worker; HTTP real fica na 2B.

O laboratório usa private.event_outbox com bigserial. A base usa realtime.event_outbox com UUIDv7 e ACK por consumidor. SourceHub persiste intenção de enriquecimento. O instalador de extensões é best-effort.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/durable-events/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Manter PGMQ local e obrigatório no perfil jobs. Usar um único caminho de publicação por tarefa. O estado de negócio fica no domínio, o fato na outbox e a reserva no PGMQ. Separar identidade do evento e progresso de leitura. Preservar o laboratório legado como fixture de compatibilidade.

Arquivos existentes ou destinos propostos — database/ddl/jobs/, database/ddl/projects/prop4you/sourcehub/ migrations novas, examples/workers/, examples/workflows/, docker/pg18-postgrest-rls/realtime/, tests/events/.

## Risks / Trade-offs

- EVT-A · Se o envio à fila falha ou PGMQ é incompatível, nenhuma alteração parcial é confirmada.
- EVT-B · Se um destino está atrasado ou perde autorização, a limpeza preserva pendências válidas e o destino revogado deixa de receber dados.
- QUE-A · Se o erro é permanente ou esgotou max_attempts, DLQ e diagnóstico ficam registrados antes da remoção da mensagem original.
- WF-A · Se o callback chega duas vezes ou fora de ordem, o estado terminal não regride e há uma única conclusão.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
