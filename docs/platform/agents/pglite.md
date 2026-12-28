# PGlite e laboratórios

Leia a [matriz exploratória](../../testing/capability-matrix.md) e o [plano dos labs](../../../openspec/changes/add-pglite-agent-labs/specs/agent-labs/spec.md). O runtime e suas dependências precisam ser instalados e versionados pelo laboratório; não se presume runner disponível.

- [ ] T0 verifica artefatos sem runtime; T1 exercita somente o subconjunto compatível em PGlite; T2 usa PG18 Karval real e descartável.
- [ ] Registrar versão, ambiente, comando, fixture sintética e classificação por teste: SUPPORTED somente com prova, REQUIRES_PG18, NOT_NEEDED justificado ou UNVERIFIED.
- [ ] Não converter ausência de recurso em sucesso. Registrar BLOCKED e encaminhar testes de extensões, RLS, concorrência e integração não demonstrados ao T2.
