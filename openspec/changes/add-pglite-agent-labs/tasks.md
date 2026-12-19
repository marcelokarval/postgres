# Wave 4 • DevEx e QA

Pré-requisitos de integração — make-ddl-installs-atomic, harden-pg18-distribution. Ver [protocolo de execução](../../README.md).

## 1. LAB-A Worktrees isolados

- [ ] 1.1 Adicionar lockfile, fixtures sintéticas, diretório por tarefa e teste de conexão Psycopg via socket com um cliente.
- [ ] 1.2 Validar round-trip de tipos, transação, rollback, reinicialização e limpeza isolada.
- [ ] 1.3 Comprovar os dois cenários LAB-A e anexar evidência de que podem criar o mesmo identificador em bases distintas e limpar apenas a própria.

## 2. LAB-B Matriz de paridade

- [ ] 2.1 Implementar sondas para UUIDv7, JSONB, funções, PGMQ, PostGIS, RLS e dependências por perfil.
- [ ] 2.2 Executar matriz em ambos, reservar concorrência, preloads, scheduler e recuperação para T2 e testar falha de gate.
- [ ] 2.3 Comprovar os dois cenários LAB-B e anexar evidência de que os resultados normalizados coincidem ou a divergência é registrada.

## 3. Encerramento

- [ ] 3.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-pglite-agent-labs --strict --no-interactive`.
