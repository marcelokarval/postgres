# SQL: design, migration e revisão

A autoridade de invariantes e transições persistentes pertence ao banco; schemas delimitam domínios, funções executam casos de uso, views são projeções e `api` é fachada. Não exponha tabelas por padrão. Consulte [modelo](../../database-centric-app-model.md) e [instalador](../../ddl-installer-prd.md).

Antes de editar:

- [ ] Localizar pacote, contrato, dependências e políticas; reservar arquivos e prefixo.
- [ ] Escolher prefixo único de quatro dígitos e `snake_case` no pacote. Nunca modificar, renumerar ou reaplicar com checksum diferente uma migration já aplicada; acrescente uma nova migration incremental. Se prefixos inéditos colidirem, interrompa a integração e coordene sua ordenação.
- [ ] Definir invariantes, transação, identidade/tenant por transação, privilégios e impacto em dados existentes; preserve IDs públicos e compatibilidade ou versione a quebra.
- [ ] Planejar casos positivo, negativo, concorrência, repetição/idempotência e rollback ou recuperação; dados exclusivamente sintéticos.
- [ ] Avaliar índices e planos com dados e cardinalidade representativos em ambiente descartável; medir antes/depois e registrar versão, parâmetros e limites. Não inferir performance de plano sem execução representativa.

Na revisão: verificar qualificações de schema, search_path seguro em funções privilegiadas, privilégios mínimos, RLS para cada operação e papel, constraints além da aplicação, nulos, atomicidade, erros, exposição, auditoria sem payload sensível e compatibilidade. Rever migração em banco já populado e vazio. Usar [função](templates/funcao.md), [policy](templates/policy.md), [migration](templates/migration.md) e [prova](templates/prova.md).

Da raiz, `bash scripts/apply-ddl-package.sh --package database/ddl/base --dry-run` verifica ordem e hashes; não executa SQL. Funcionalidade e isolamento exigem T2 no PG18 Karval descartável. Confira execução e pré-requisitos próprios do laboratório antes de atribuir PASS.
