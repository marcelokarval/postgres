# ADR 0001 — Instância única e federação futura

Estado aceito para o escopo atual. Responsável pela manutenção é Coordenação. Fontes são o [design da baseline](../../../openspec/changes/add-platform-baseline/design.md), a [spec de governança](../../../openspec/changes/add-platform-baseline/specs/platform-governance/spec.md) e as [decisões ratificadas](../../../openspec/coverage/decisions.md).

## Contexto e decisão

O plano atual trabalha com uma instância PostgreSQL. Isso não significa uma única base de dados. A política existente admite bases de produto distintas e mantém o agendador central na base `postgres`. FDW, divisão entre clusters e deploy produtivo estão fora da fase atual.

Federação por FDW ou um segundo cluster exige uma nova decisão arquitetural, métrica que justifique a mudança e aprovação posterior. Nenhum experimento ou documento de topologia futura autoriza implantação por si só.

## Consequências

Módulos e provas devem respeitar a fronteira da instância atual. Uma proposta futura deve documentar consistência, falhas, segurança, custos operacionais e evidências, além da métrica e aprovação exigidas. A [política de cron](../../pg18-multidb-cron-policy.md) descreve a separação entre bases sem presumir federação.
