# Invariantes transacionais e isolamento

## Why

Os helpers 0003–0009 já estão versionados. O trigger de UPDATE pode conservar o ator anterior. A prova privada tem RLS própria e os pacotes de produto ainda exigem autorização testada sob papéis reais.

## What Changes

- DOM-A · Identidade e autoria — validar referências canônicas prefixo + UUIDv7 e atribuir a última mudança ao ator atual.
- DOM-B · Contexto e isolamento — estabelecer papel e contexto transacional derivados da identidade validada.
- DOM-C · Qualidade de dados — validar JSONB por versão, tipo, tamanho e campos obrigatórios e explicitar país na normalização.
- DOM-D · Projeções e trilha — preservar linhagem e autorização da ingestão à projeção.

## Capabilities

### New Capabilities

- `domain-invariants`: Invariantes transacionais e isolamento.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

database/ddl/base/ novas migrations, database/ddl/projects/prop4you/ novas migrations, tests/domain/, docs/conventions/.

Auditoria DDL-02, auditoria §3 · Wave 1 · Banco de dados. Consulte [design](design.md) e [tarefas](tasks.md).
