# Recuperação, capacidade e aceite integrado

## Context

Wave 5 · Operações e QA · DIST-10, AI-01, auditoria §8. Dependências de integração — deliver-durable-events, add-fastapi-contracts (2B), add-pglite-agent-labs.

A RC1 documenta laboratório local. Os artefatos herdados de backup e telemetria precisam de uma prova completa sobre o mesmo digest que executa o produto.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/platform-readiness/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Validar em laboratório isolado com fixtures. Preservar a imagem anterior e o backup compatível. Só propor separação física após medir saturação. Publicação e deploy produtivo ficam fora da mudança.

Arquivos existentes ou destinos propostos — docs/operations/, tests/recovery/, tests/load/, docs/reports/platform/, .github/workflows/platform-acceptance.yml.

## Risks / Trade-offs

- OPS-A · Se um segmento requerido não está disponível, a prova falha sem modificar o cluster de origem.
- OPS-B · Se falta teste obrigatório ou uma métrica excede o limite, a promoção permanece bloqueada com responsável e motivo.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
