# Governança e ponto de partida

## Context

Wave 0 · Coordenação · AI-01. Dependências de integração — -.

AGENTS.md §10 e docs/canonical-docs-index.md §8 ainda indicavam o instalador como próximo trabalho. Os relatos de prova abrangem objetos experimentais e release local com níveis de aceite distintos.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/platform-governance/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Preservar evidências históricas. Derivar sumários de um único catálogo versionado com owner, status, caminho, revisão e teste por capacidade. Documentar a diferença entre prova privada PostgREST e alvo FastAPI.

Arquivos existentes ou destinos propostos — AGENTS.md, README.md, llms.txt, llms-full.txt, docs/canonical-docs-index.md, docs/decisions/, docs/platform/, scripts/check-platform-docs.py.

## Risks / Trade-offs

- GOV-01 · Se um link interno some ou o estado accepted não tem evidência, o verificador falha citando caminho e campo.
- GOV-02 · Se não existe runner para uma prova, o relatório registra BLOCKED com motivo e mantém a prova aberta.
- GOV-03 · Se dois agentes reivindicam o mesmo arquivo, a segunda tarefa fica aguardando divisão explícita de escopo.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
