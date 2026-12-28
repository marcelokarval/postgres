# Wave 0.4: entrega coordenada por agentes

## Why

O plano possui 254 tarefas e gates de evidência; a coordenação manual de arquivos, dependências e revisões pode criar colisões ou revalidar tarde demais. Uma fila operacional e candidatos de evidência reduzem trabalho repetido sem mudar o contrato de progresso ou transformar resultados históricos em prova atual.

## What Changes

- Introduzir reservas de tarefas e caminhos, worktrees isoladas, preparação para revisão e espera explícita por runtime.
- Preparar candidatos de evidência e inspecionar invalidação e métricas sem registrar aprovação automaticamente.
- Documentar pacotes paralelos elegíveis, consolidação e revisão contínua, com cenários positivos e negativos.
- Esta change operacional é adicional às 254 tarefas existentes; não altera sua contagem, dependências, evidências ou aceite.

## Capabilities

### New Capabilities

- `agent-delivery`: coordenação operacional de agentes, reservas e evidências.

### Modified Capabilities

Nenhuma spec aceita é modificada.

## Impact

Governança e infraestrutura: scripts de fila e evidências, testes T0, [runbook](../../../docs/operations/agent-delivery.md), operação Git e revisão. Não altera runtime de produção nem promove a RC1, DDL ou Prop4You. Implementação e validação devem ser aceitas antes de arquivar esta change.
