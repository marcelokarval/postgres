# PGlite por tarefa e paridade com PG18

## Why

O laboratório existente usa Swarm. Precisamos de um ambiente rápido isolado e de um teste de paridade que declare as limitações de cada runtime.

## What Changes

- LAB-A · Worktrees isolados — fornecer init, seed, test e teardown restritos ao recurso da tarefa.
- LAB-B · Matriz de paridade — classificar suporte por teste e reportar versão do engine e das extensões.

## Capabilities

### New Capabilities

- `agent-labs`: PGlite por tarefa e paridade com PG18.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

examples/pglite/, docs/testing/capability-matrix.md, tests/parity/, .github/workflows/agent-labs.yml.

Auditoria DEV-01 · 1-lab e Wave 4 · DevEx e QA. Consulte [design](design.md) e [tarefas](tasks.md).
