# Instalação atômica e laboratório isolado

## Why

scripts/apply-ddl-package.sh usa basename, consulta de histórico separada e gravação posterior ao commit. O laboratório fixa 10 migrations e recria uma base.

## What Changes

- DDL-A · Plano determinístico — resolver IDs estáveis, dependências, ordem e checksum antes da execução.
- DDL-B · Commit consistente — garantir atomicidade de cada arquivo e seu estado aplicado no mesmo backend SQL.
- DDL-C · Laboratórios descartáveis — limitar reset a recursos de laboratório identificados e exclusivos da tarefa.

## Capabilities

### New Capabilities

- `ddl-installation`: Instalação atômica e laboratório isolado.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

scripts/apply-ddl-package.sh, scripts/proof-*.sh, database/ddl/manifests/, database/ddl/README.md, tests/installer/.

Auditoria DDL-01, DIST-08 · Wave 1 · Ferramentas SQL. Consulte [design](design.md) e [tarefas](tasks.md).
