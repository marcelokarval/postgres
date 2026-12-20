# Migration incremental

Pacote: `<pacote>`; arquivo novo: `NNNN_nome_snake_case.sql`; reserva/owner: preencher. Verifique unicidade no pacote, dependências e sequência de instalação. Preserve arquivos aplicados e seus checksums; não os edite nem renumere. Se números inéditos colidirem, coordene antes de integrar.

Exemplo ilustrativo a adaptar ao manifesto do pacote:

```sql
-- NNNN_adicionar_observacao.sql; banco descartável
ALTER TABLE exemplo.item ADD COLUMN observacao text;
```

Planeje expansão, preenchimento e restrição de forma compatível; documente recuperação, locks, índices e dados existentes. Prove instalação limpa e atualização incremental, inclusive falha/rollback, em runtime apropriado. Dry-run de `scripts/apply-ddl-package.sh` só verifica ordem e hashes.
