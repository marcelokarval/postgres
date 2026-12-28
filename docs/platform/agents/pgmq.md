# PGMQ e eventos

Consulte [eventos duráveis](../../../openspec/changes/deliver-durable-events/specs/durable-events/spec.md) e o [template de evento](templates/evento.md). Defina identidade do evento, versão, produtor, consumidor, contrato e tratamento de dados. Escreva fato e outbox na mesma transação; publique com worker após commit. Uma fila isolada não demonstra entrega ponta a ponta.

- [ ] Testar rollback sem evento publicável e recuperação após queda entre commit e publicação.
- [ ] Projetar consumidor idempotente para entrega repetida, visibilidade/lease, reprocessamento e tratamento de falhas permanentes; não presumir exactly-once.
- [ ] Registrar tentativas, observabilidade sem payload bruto e regra de retenção; testar falha, repetição e isolamento entre tenants no runtime apropriado.
- [ ] Verificar concorrência e semântica efetiva de PGMQ em PG18 real; T0 ou simulação não demonstram garantias operacionais.
