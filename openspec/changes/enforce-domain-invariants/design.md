# Invariantes transacionais e isolamento

## Context

Wave 1 · Banco de dados · DDL-02, auditoria §3. Dependências de integração — add-platform-baseline.

Os helpers 0003–0009 já estão versionados. O trigger de UPDATE pode conservar o ator anterior. A prova privada tem RLS própria e os pacotes de produto ainda exigem autorização testada sob papéis reais.

## Goals / Non-Goals

Entregar a capacidade descrita em [spec.md](specs/domain-invariants/spec.md) e suas provas. Escopo restrito a uma instância. FDW, divisão de clusters e deploy produtivo ficam fora.

## Decisions

Fixar convenções de domínio sem embutir DDL de produto na imagem. Usar funções explícitas de transição, checks e testes pgTAP. Reservar base 0011–0019 para esta frente e novos números só após verificar colisões. Submeter o manifesto ao responsável pelo instalador.

Arquivos existentes ou destinos propostos — database/ddl/base/ novas migrations, database/ddl/projects/prop4you/ novas migrations, tests/domain/, docs/conventions/.

## Risks / Trade-offs

- DOM-A · Se a versão é obsoleta ou o prefixo está inativo, a operação retorna erro de domínio estável sem mutação.
- DOM-B · Se falta identidade exigida ou a entidade pertence a outro tenant, o papel da aplicação não retorna nem modifica a linha.
- DOM-C · Se promotion_gates está ausente, nulo, inválido ou incompleto, o registro é recusado com erro identificável.
- DOM-D · Se a revisão ou dependência obrigatória está pendente, a promoção fica bloqueada e deixa motivo auditável.

## Migration Plan

Registrar baseline e reproduzir os cenários no laboratório. Integrar em PR isolado. Reverter arquivos e pins pelo commit se necessário. Para estado já persistido, usar migração corretiva ou restauração ensaiada com validação de compatibilidade. Nunca editar o histórico aplicado.
