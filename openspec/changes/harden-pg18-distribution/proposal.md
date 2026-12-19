# Distribuição PG18 e orçamento de recursos

## Why

nix/config.nix fixa 18.0. O stack Portainer combina 3 GB de shared_buffers com limite de 2560M, 500 conexões e work_mem de 128MB. O Dockerfile seleciona artefatos por busca no store.

## What Changes

- DIST-A · Release verificável — produzir builds fixados por origem e declarar versões reais das extensões.
- DIST-B · Perfil Swarm — validar orçamento de RAM, conexões, logs e referência imutável antes da promoção.
- DIST-C · CI por impacto — executar verificações conforme caminhos e tornar omissões explícitas.

## Capabilities

### New Capabilities

- `pg18-distribution`: Distribuição PG18 e orçamento de recursos.

### Modified Capabilities

Nenhuma spec anterior no OpenSpec.

## Impact

nix/config.nix, nix/ext/, flake.lock, Dockerfile-18, docker/postgres18.portainer.stack.yml, scripts/validate-pg18.sh, .github/workflows/pg18-validation*.yml.

Auditoria DIST-01..07, DIST-09 · Wave 1 · Infraestrutura. Consulte [design](design.md) e [tarefas](tasks.md).
