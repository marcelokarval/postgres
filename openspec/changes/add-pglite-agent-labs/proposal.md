# PGlite por tarefa e paridade com PG18

## Why

O laboratório existente usa Swarm. Precisamos de um ambiente rápido isolado e de um teste de paridade que declare as limitações de cada runtime.

## What Changes

- LAB-A · Worktrees isolados — fornecer init, seed, test e teardown restritos ao recurso da tarefa.
- LAB-B · Matriz de paridade — classificar suporte por teste e reportar versão do engine e das extensões.
- Pacote interno Karval PGlite com dependências pinadas, assets SQL rastreáveis, manifesto de capacidades e dados sintéticos isolados; o pacote é laboratório, não substituto da imagem PG18.

## Capabilities

### New Capabilities

- `agent-labs`: PGlite por tarefa e paridade com PG18.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

examples/pglite/, docs/testing/capability-matrix.md, tests/parity/, .github/workflows/agent-labs.yml.

Auditoria DEV-01 · 1-lab e Wave 4 · DevEx e QA. Consulte [design](design.md) e [tarefas](tasks.md).
