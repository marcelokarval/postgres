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

## Adendo Wave 0.3 · cache e observabilidade da CI

A execução separa preparação, restauração de cache, build, provas e publicação de evidências em steps identificáveis. Cada step registra duração e estado por SHA; operações longas emitem heartbeat e amostras disponíveis de CPU, memória e disco. Logs e evidências seguem allowlist sanitizada; indisponibilidade de métricas e falha de emissão são explícitas, sem expor segredos ou dados pessoais.

O cache é uma otimização, não uma prova de correção: sua chave e proveniência identificam entradas fixadas, lock, plataforma e arquitetura. Não depende de credenciais ou cache privado upstream e não contém segredos. Ensaios cold e warm com entradas iguais comparam artefatos e manifestos esperados, reportam hit/miss e duração e executam os mesmos gates obrigatórios. Divergência, conteúdo comprometido ou proveniência inválida impede promoção até evidência válida.

O timeout é configurável por job até 360 minutos. A concorrência distingue workflow e ref, preserva validações e promoções necessárias e só cancela execução obsoleta quando a política declarada permite; timeout e cancelamento não são PASS. A homologação exige execução real no runner KVM compatível, com SHA, ambiente, comandos, recursos disponíveis e resultados cold/warm sanitizados. Runner indisponível, falha ou cancelamento mantém a prova pendente e bloqueia promoção dependente; validação estática não substitui KVM.
