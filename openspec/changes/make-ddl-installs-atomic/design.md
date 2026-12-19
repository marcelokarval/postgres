# Instalação atômica e laboratório isolado

## Context

Wave 1 · Ferramentas SQL · DDL-01, DIST-08. Dependências de integração — add-platform-baseline.

scripts/apply-ddl-package.sh usa basename, consulta de histórico separada e gravação posterior ao commit. O laboratório fixa 10 migrations e recria uma base.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/ddl-installation/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Usar uma conexão coordenadora e lock por banco e registro de migrations. Planejar todas as dependências antes de escrever. Uma transação por arquivo transacional inclui ledger de sucesso. Operações incompatíveis exigem procedimento separado e retomável. Preservar mapeamento histórico e checksums.

Arquivos existentes ou destinos propostos — scripts/apply-ddl-package.sh, scripts/proof-*.sh, database/ddl/manifests/, database/ddl/README.md, tests/installer/.

## Risks / Trade-offs

- DDL-A · Se há ciclo, drift, schema de tracking incompatível ou colisão de ID, o plano aborta antes do primeiro DDL mutante.
- DDL-B · Se ocorre falha antes da confirmação ou indisponibilidade de tracking, o mesmo arquivo não fica aplicado sem registro e a retomada converge.
- DDL-C · Se o destino é compartilhado, ambíguo ou sem marcador de laboratório, a prova aborta antes de encerrar sessões ou remover dados.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
