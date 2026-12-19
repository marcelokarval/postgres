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

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate deliver-durable-events --strict --no-interactive`.
