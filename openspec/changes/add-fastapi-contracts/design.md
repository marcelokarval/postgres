# FastAPI, mocks e clientes gerados

## Context

Wave 2 · API e contratos · API-01. Dependências de integração — make-ddl-installs-atomic, enforce-domain-invariants.

A fachada api.* já oferece diagnóstico. Falta um exemplo de produto com contrato HTTP, injeção transacional e SDK independente do frontend.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/fastapi-contracts/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Exemplo sintético fora da imagem. FastAPI + Pydantic e Psycopg 3 async. O gateway chama SQL parametrizado e mantém contexto e operação na mesma transação. A camada HTTP controla identidade e contratos. A fila da wave 3 usará a operação assíncrona definida aqui.

Arquivos existentes ou destinos propostos — examples/fastapi/, docs/integrations/fastapi.md, docs/contracts/, .github/workflows/integration-contracts.yml.

## Risks / Trade-offs

- API-A · Se uma nova versão remove campo obrigatório ou altera operationId sem versão compatível, a CI falha e identifica a operação.
- API-B · Se a configuração de produção solicita mock, o processo recusa iniciar.
- API-C · Se um gerador quebra a referência pública ou o formato de erro, a suíte indica cliente, operação e campo.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
