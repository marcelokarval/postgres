# PGlite por tarefa e paridade com PG18

## Context

1-lab (init/seed/T1 elegível após governança) e Wave 4 (paridade completa) · DevEx e QA · DEV-01. Dependências de integração — make-ddl-installs-atomic, harden-pg18-distribution.

O laboratório existente usa Swarm. Precisamos de um ambiente rápido isolado e de um teste de paridade que declare as limitações de cada runtime.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/agent-labs/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Fixar Node, PGlite PG18, socket e plugins após conferir compatibilidade. Usar os mesmos arquivos SQL elegíveis por manifesto. T0 é estático, T1 é PGlite e T2 usa a imagem real. PGlite não homologa concorrência de produção.

Arquivos existentes ou destinos propostos — examples/pglite/, docs/testing/capability-matrix.md, tests/parity/, .github/workflows/agent-labs.yml.

## Risks / Trade-offs

- LAB-A · Se o diretório está fora do workspace da tarefa ou sem marcador, o processo recusa limpar.
- LAB-B · Se um teste obrigatório exige extensão indisponível em T1, ele fica REQUIRES_PG18 e o aceite aguarda T2.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
