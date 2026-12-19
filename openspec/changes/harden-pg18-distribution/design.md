# Distribuição PG18 e orçamento de recursos

## Context

Wave 1 · Infraestrutura · DIST-01..07, DIST-09. Dependências de integração — add-platform-baseline.

nix/config.nix fixa 18.0. O stack Portainer combina 3 GB de shared_buffers com limite de 2560M, 500 conexões e work_mem de 128MB. O Dockerfile seleciona artefatos por busca no store.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/pg18-distribution/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Manter as linhas legadas e a separação entre imagem e produto. A referência da auditoria é 18.7. Confirmar a minor mantida da série 18 no início, registrar decisão, hash e compatibilidade. Avaliar mudança de extensão por extensão.

Arquivos existentes ou destinos propostos — nix/config.nix, nix/ext/, flake.lock, Dockerfile-18, docker/postgres18.portainer.stack.yml, scripts/validate-pg18.sh, .github/workflows/pg18-validation*.yml.

## Risks / Trade-offs

- DIST-A · Se falta artefato obrigatório ou há mais de uma biblioteca candidata, o build falha com o nome do artefato.
- DIST-B · Se shared_buffers iguala ou excede o limite ou release usa tag mutável, a validação reprova o perfil.
- DIST-C · Se um passo obrigatório foi omitido, o job de promoção recusa o relatório incompleto.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
