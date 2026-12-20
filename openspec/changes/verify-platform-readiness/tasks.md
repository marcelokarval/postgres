# Wave 5 • Operações e QA

Pré-requisitos de integração — deliver-durable-events, add-fastapi-contracts (2B), add-pglite-agent-labs. Ver [protocolo de execução](../../README.md).

## 1. OPS-A Recuperação verificável

- [ ] 1.1 Documentar runbook, retenção, pré-requisitos, RPO/RTO e rollback de imagem e DDL.
- [ ] 1.2 Ensaiar restore, recuperação e reconciliação dos jobs e extensões, registrar tempos e consistência.
- [ ] 1.3 Comprovar os dois cenários OPS-A e anexar evidência de que o primeiro marcador está presente, o segundo ausente e RPO/RTO medidos atendem objetivos previamente escritos.

## 2. OPS-B Aceite de release

- [ ] 2.1 Definir dataset e carga reproduzíveis, limites por perfil e métricas de tempo até mock, SDK e ambiente por agente.
- [ ] 2.2 Executar ponta a ponta em clone limpo, validar docs e guias com agente novo e emitir decisão com evidências.
- [ ] 2.3 Comprovar os dois cenários OPS-B e anexar evidência de que P50/P95/P99, throughput, RAM, WAL, locks, autovacuum, pool e atraso de fila ficam registrados e comparados ao orçamento.

## 3. Wave 0.1 • provas por regra

- [ ] 3.1 [BR-RESTORE] Recuperar até ponto conhecido. Implementar ou verificar a regra e registrar testes BR-RESTORE-OK e BR-RESTORE-EX em T2. Fase 5; decisões D16.
- [ ] 3.2 [BR-ROLLBACK] Verificar retorno de versão. Implementar ou verificar a regra e registrar testes BR-ROLLBACK-OK e BR-ROLLBACK-EX em T2. Fase 5; decisões D16, D09.
- [ ] 3.3 [BR-LOAD] Medir capacidade com orçamento prévio. Implementar ou verificar a regra e registrar testes BR-LOAD-OK e BR-LOAD-EX em T2. Fase 5; decisões D15, D16.
- [ ] 3.4 [BR-AIO] Avaliar I/O do PG18. Implementar ou verificar a regra e registrar testes BR-AIO-OK e BR-AIO-EX em T2. Fase 5; decisões D15.
- [ ] 3.5 [BR-HANDOFF] Validar entrega a outro agente. Implementar ou verificar a regra e registrar testes BR-HANDOFF-OK e BR-HANDOFF-EX em T2. Fase 5; decisões D17.
- [ ] 3.6 [BR-BACKUP] Testar cadeia de backups. Implementar ou verificar a regra e registrar testes BR-BACKUP-OK e BR-BACKUP-EX em T2. Fase 5; decisões D16.

- [ ] 3.7 [BR-RECOVERYEFFECT] Reconciliar efeitos depois de restore. Provar BR-RECOVERYEFFECT-OK e BR-RECOVERYEFFECT-EX em T2. Fase 5; decisões D16, D09.

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate verify-platform-readiness --strict --no-interactive`.
