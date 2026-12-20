# Wave 4 • DevEx e QA

Laboratório rápido 1-lab após governança; paridade completa Wave 4 depende de make-ddl-installs-atomic, harden-pg18-distribution. Ver [protocolo de execução](../../README.md).

## 1. LAB-A Worktrees isolados

- [x] 1.1 Adicionar lockfile, fixtures sintéticas, diretório por tarefa e teste de conexão Psycopg via socket com um cliente.
- [x] 1.2 Validar round-trip de tipos, transação, rollback, reinicialização e limpeza isolada.
- [x] 1.3 Comprovar os dois cenários LAB-A e anexar evidência de que podem criar o mesmo identificador em bases distintas e limpar apenas a própria.

## 2. LAB-B Matriz de paridade

- [ ] 2.1 Implementar sondas para UUIDv7, JSONB, funções, PGMQ, PostGIS, RLS e dependências por perfil.
- [ ] 2.2 Executar matriz em ambos, reservar concorrência, preloads, scheduler e recuperação para T2 e testar falha de gate.
- [ ] 2.3 Comprovar os dois cenários LAB-B e anexar evidência de que os resultados normalizados coincidem ou a divergência é registrada.

## 3. Wave 0.1 • provas por regra

- [ ] 3.1 [BR-ISOLATE] Isolar diretórios e portas. Implementar ou verificar a regra e registrar testes BR-ISOLATE-OK e BR-ISOLATE-EX em T1. Fase 1-lab + 4; decisões D14.
- [ ] 3.2 [BR-SEED] Recriar fixtures. Implementar ou verificar a regra e registrar testes BR-SEED-OK e BR-SEED-EX em T1. Fase 1-lab + 4; decisões D14.
- [ ] 3.3 [BR-SOCKET] Verificar driver Psycopg. Implementar ou verificar a regra e registrar testes BR-SOCKET-OK e BR-SOCKET-EX em T1. Fase 1-lab + 4; decisões D14.
- [ ] 3.4 [BR-CAP] Classificar recursos por runtime. Implementar ou verificar a regra e registrar testes BR-CAP-OK e BR-CAP-EX em T2. Fase 1-lab + 4; decisões D14, D15.
- [ ] 3.5 [BR-DIFF] Comparar o mesmo DDL. Implementar ou verificar a regra e registrar testes BR-DIFF-OK e BR-DIFF-EX em T2. Fase 1-lab + 4; decisões D14.
- [ ] 3.6 [BR-PROMOTE] Reservar provas reais. Implementar ou verificar a regra e registrar testes BR-PROMOTE-OK e BR-PROMOTE-EX em T2. Fase 1-lab + 4; decisões D14.

- [ ] 3.7 [BR-LABEARLY] Antecipar laboratório rápido. Provar BR-LABEARLY-OK e BR-LABEARLY-EX em T1. Fase 1-lab + 4; decisões D14, D01.

- [ ] 3.8 [BR-KARVALPKG] Empacotar laboratório interno. Provar BR-KARVALPKG-OK e BR-KARVALPKG-EX em T1. Fase 1-lab + 4; decisões D01, D14, D15.
- [ ] 3.9 [BR-LABASSET] Rastrear assets SQL. Provar BR-LABASSET-OK e BR-LABASSET-EX em T1. Fase 1-lab + 4; decisões D10, D14.
- [ ] 3.10 [BR-LABPRELOAD] Compor preload do laboratório. Provar BR-LABPRELOAD-OK e BR-LABPRELOAD-EX em T1. Fase 1-lab + 4; decisões D14, D15.
- [ ] 3.11 [BR-LABMANIFEST] Identificar ambiente e dados. Provar BR-LABMANIFEST-OK e BR-LABMANIFEST-EX em T1. Fase 1-lab + 4; decisões D14, D15.
- [ ] 3.12 [BR-LABPARITY] Provar paridade por teste. Provar BR-LABPARITY-OK e BR-LABPARITY-EX em T2. Fase 1-lab + 4; decisões D10, D14, D15.

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-pglite-agent-labs --strict --no-interactive`.
