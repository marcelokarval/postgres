# FastAPI, mocks e clientes gerados

## Context

Wave 2A (contratos) e 2B (integração) · API-01. 2A após governança. 2B após Wave 3, DDL, domínio e imagem.

A fachada api.* já oferece diagnóstico. Falta um exemplo de produto com contrato HTTP, injeção transacional e SDK independente do frontend.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/fastapi-contracts/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Exemplo sintético fora da imagem. FastAPI + Pydantic e Psycopg 3 async. O gateway chama SQL parametrizado e mantém contexto e operação na mesma transação. A camada HTTP controla identidade e contratos. Wave 2A define e simula a operação assíncrona e gera SDKs. Wave 3 implementa a intenção e o transporte com harness próprio. Wave 2B prova 202 real e paridade antes de arquivar. Componentes compartilhados têm catálogo, versão e composição explícita.

Arquivos existentes ou destinos propostos — examples/fastapi/, docs/integrations/fastapi.md, docs/contracts/, .github/workflows/integration-contracts.yml.

### Existência e geração

O catálogo de [existência e fixtures](../../../docs/contracts/mock-existence.md) especifica os estados visível, ausência, desconhecido e invisibilidade, exemplos por operação e manifesto componível. Modelos Pydantic v2 validam entradas, saídas e fixtures antes de exportar o snapshot aprovado. O mesmo snapshot e ferramentas fixadas alimentam a geração automatizada dos três SDKs; CI detecta drift e exercita os cenários em mock (2A) e PG18 (2B). A política por contrato define null, omissão, ciclo e relações sem revelar escopos não autorizados; indisponibilidade não vira vazio. Perfis são funcionais, não prova de desempenho.

## Risks / Trade-offs

- API-A · Se uma nova versão remove campo obrigatório ou altera operationId sem versão compatível, a CI falha e identifica a operação.
- API-B · Se a configuração de produção solicita mock, o processo recusa iniciar.
- API-C · Se um gerador quebra a referência pública ou o formato de erro, a suíte indica cliente, operação e campo.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
