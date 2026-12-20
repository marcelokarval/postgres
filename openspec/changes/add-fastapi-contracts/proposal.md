# FastAPI, mocks e clientes gerados

## Why

A fachada api.* já oferece diagnóstico. Falta um exemplo de produto com contrato HTTP, injeção transacional e SDK independente do frontend.

## What Changes

- API-A · Contrato estável — definir createItem, listItems, getItem e getOperation com IDs estáveis, erros tipados e paginação.
- API-B · Mock e runtime — usar os mesmos routers e modelos para fixture e gateway real.
- API-C · SDKs reproduzíveis — derivar clientes Python, TypeScript e Dart de uma única especificação aprovada.

- Especificar estados de existência, isolamento de escopo, fixtures componíveis e validação Pydantic v2; automatizar geração e detecção de drift dos SDKs. Ver [catálogo proposto](../../../docs/contracts/mock-existence.md).

## Capabilities

### New Capabilities

- `fastapi-contracts`: FastAPI, mocks e clientes gerados.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

examples/fastapi/, docs/integrations/fastapi.md, docs/contracts/, .github/workflows/integration-contracts.yml.

Auditoria API-01 · Wave 2A (contrato/mock/SDK) e 2B (integração após Wave 3) · API e contratos. Consulte [design](design.md) e [tarefas](tasks.md).
