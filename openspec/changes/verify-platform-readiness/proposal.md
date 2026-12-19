# Recuperação, capacidade e aceite integrado

## Why

A RC1 documenta laboratório local. Os artefatos herdados de backup e telemetria precisam de uma prova completa sobre o mesmo digest que executa o produto.

## What Changes

- OPS-A · Recuperação verificável — restaurar um backup e recuperar até ponto conhecido em ambiente descartável.
- OPS-B · Aceite de release — vincular laudos a SHA, digest, perfil e orçamento de desempenho aprovado antes do teste.

## Capabilities

### New Capabilities

- `platform-readiness`: Recuperação, capacidade e aceite integrado.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

docs/operations/, tests/recovery/, tests/load/, docs/reports/platform/, .github/workflows/platform-acceptance.yml.

Auditoria DIST-10, AI-01, auditoria §8 · Wave 5 · Operações e QA. Consulte [design](design.md) e [tarefas](tasks.md).
