# Wave 3 • Assíncrono

Pré-requisitos de integração — harden-pg18-distribution, add-fastapi-contracts. Ver [protocolo de execução](../../README.md).

## 1. EVT-A Publicação transacional

- [ ] 1.1 Exigir capacidade PGMQ e criar registry e envelope versionado com referências, tenant e correlação.
- [ ] 1.2 Ligar pedido de enriquecimento e operação sintética ao enqueue e testar rollback, repetição e fan-out.
- [ ] 1.3 Comprovar os dois cenários EVT-A e anexar evidência de que o 202 referencia uma operação consultável e apenas uma tarefa por destino.

## 2. EVT-B Replay por consumidor

- [ ] 2.1 Projetar cursor e varredura de pendências por destino sem depender só da ordem do UUID ou sequência e versionar protocolo.
- [ ] 2.2 Implementar reconexão LISTEN, catch-up, ACK, limites de buffer e testes de reconciliação.
- [ ] 2.3 Comprovar os dois cenários EVT-B e anexar evidência de que ambos os eventos chegam ao assinante autorizado e duplicatas são reconhecidas.

## 3. QUE-A Retentativas limitadas

- [ ] 3.1 Implementar worker independente com read, set_vt, archive, jitter e reprocessamento autorizado.
- [ ] 3.2 Testar dois workers, crash, VT vencido, erro permanente e retry manual sem duplicar efeito.
- [ ] 3.3 Comprovar os dois cenários QUE-A e anexar evidência de que a nova tentativa usa a mesma chave e reconcilia o resultado antes de repetir.

## 4. WF-A Integrações assíncronas

- [ ] 4.1 Criar adaptadores e doubles locais, distinguir fila interna das ferramentas e registrar cron em postgres para o banco do produto.
- [ ] 4.2 Testar timeout, callback, cron sem sobreposição e métricas de idade, tentativas e DLQ.
- [ ] 4.3 Comprovar os dois cenários WF-A e anexar evidência de que a operação continua pendente até callback autenticado ou reconciliação.

## 5. Wave 0.1 • provas por regra

- [ ] 5.1 [BR-QUEUE] Exigir PGMQ operacional. Implementar ou verificar a regra e registrar testes BR-QUEUE-OK e BR-QUEUE-EX em T2.
- [ ] 5.2 [BR-SEND] Enfileirar atomicamente. Implementar ou verificar a regra e registrar testes BR-SEND-OK e BR-SEND-EX em T2.
- [ ] 5.3 [BR-ENV] Versionar envelope mínimo. Implementar ou verificar a regra e registrar testes BR-ENV-OK e BR-ENV-EX em T2.
- [ ] 5.4 [BR-FAN] Separar destinos independentes. Implementar ou verificar a regra e registrar testes BR-FAN-OK e BR-FAN-EX em T2.
- [ ] 5.5 [BR-CURSOR] Recuperar commits fora de ordem. Implementar ou verificar a regra e registrar testes BR-CURSOR-OK e BR-CURSOR-EX em T2.
- [ ] 5.6 [BR-ACK] Deduplicar ACK. Implementar ou verificar a regra e registrar testes BR-ACK-OK e BR-ACK-EX em T2.
- [ ] 5.7 [BR-RECONNECT] Retomar canal sem perda permanente. Implementar ou verificar a regra e registrar testes BR-RECONNECT-OK e BR-RECONNECT-EX em T2.
- [ ] 5.8 [BR-SCOPE] Revalidar escopo de realtime. Implementar ou verificar a regra e registrar testes BR-SCOPE-OK e BR-SCOPE-EX em T2.
- [ ] 5.9 [BR-STATE] Vincular transições à intenção. Implementar ou verificar a regra e registrar testes BR-STATE-OK e BR-STATE-EX em T2.
- [ ] 5.10 [BR-PRIO] Separar prioridade e agenda. Implementar ou verificar a regra e registrar testes BR-PRIO-OK e BR-PRIO-EX em T2.
- [ ] 5.11 [BR-LEASE] Renovar reserva. Implementar ou verificar a regra e registrar testes BR-LEASE-OK e BR-LEASE-EX em T2.
- [ ] 5.12 [BR-RETRY] Limitar retentativas. Implementar ou verificar a regra e registrar testes BR-RETRY-OK e BR-RETRY-EX em T2.
- [ ] 5.13 [BR-DLQ] Preservar diagnóstico. Implementar ou verificar a regra e registrar testes BR-DLQ-OK e BR-DLQ-EX em T2.
- [ ] 5.14 [BR-REDRIVE] Governar reprocessamento. Implementar ou verificar a regra e registrar testes BR-REDRIVE-OK e BR-REDRIVE-EX em T2.
- [ ] 5.15 [BR-EFFECT] Reconciliar efeito incerto. Implementar ou verificar a regra e registrar testes BR-EFFECT-OK e BR-EFFECT-EX em T2.
- [ ] 5.16 [BR-EXTERNAL] Separar aceite de conclusão. Implementar ou verificar a regra e registrar testes BR-EXTERNAL-OK e BR-EXTERNAL-EX em T2.
- [ ] 5.17 [BR-CALLBACK] Aplicar callback terminal uma vez. Implementar ou verificar a regra e registrar testes BR-CALLBACK-OK e BR-CALLBACK-EX em T2.
- [ ] 5.18 [BR-CRON] Conciliar trabalhos vencidos. Implementar ou verificar a regra e registrar testes BR-CRON-OK e BR-CRON-EX em T2.
- [ ] 5.19 [BR-CANCEL] Tratar cancelamento durante execução. Implementar ou verificar a regra e registrar testes BR-CANCEL-OK e BR-CANCEL-EX em T2.
- [ ] 5.20 [BR-METRICS] Monitorar backlog por destino. Implementar ou verificar a regra e registrar testes BR-METRICS-OK e BR-METRICS-EX em T2.

## 6. Encerramento

- [ ] 6.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate deliver-durable-events --strict --no-interactive`.
