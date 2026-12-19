# Wave 5 • Operações e QA

Pré-requisitos de integração — deliver-durable-events, add-pglite-agent-labs. Ver [protocolo de execução](../../README.md).

## 1. OPS-A Recuperação verificável

- [ ] 1.1 Documentar runbook, retenção, pré-requisitos, RPO/RTO e rollback de imagem e DDL.
- [ ] 1.2 Ensaiar restore, recuperação e reconciliação dos jobs e extensões, registrar tempos e consistência.
- [ ] 1.3 Comprovar os dois cenários OPS-A e anexar evidência de que o primeiro marcador está presente, o segundo ausente e RPO/RTO medidos atendem objetivos previamente escritos.

## 2. OPS-B Aceite de release

- [ ] 2.1 Definir dataset e carga reproduzíveis, limites por perfil e métricas de tempo até mock, SDK e ambiente por agente.
- [ ] 2.2 Executar ponta a ponta em clone limpo, validar docs e guias com agente novo e emitir decisão com evidências.
- [ ] 2.3 Comprovar os dois cenários OPS-B e anexar evidência de que P50/P95/P99, throughput, RAM, WAL, locks, autovacuum, pool e atraso de fila ficam registrados e comparados ao orçamento.

## 3. Encerramento

- [ ] 3.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate verify-platform-readiness --strict --no-interactive`.
