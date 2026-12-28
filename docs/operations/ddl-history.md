<!-- impact: ddl -->
# Planejamento offline com histórico legado

`scripts/ddl-history.py` combina o planejador do manifesto com uma exportação completa de `base.ddl_migrations`. Ele valida todo o manifesto e todo o histórico antes de imprimir qualquer plano. A identidade histórica é a pasta final usada pelo instalador legado (`package_name`) mais `filename`; a correspondência com o arquivo qualificado deve ser única em todo o manifesto. Um registro desconhecido ou que corresponda a mais de um arquivo interrompe o plano, mesmo que os checksums sejam iguais. Toda linha precisa ter checksum igual ao manifesto. Linhas `applied` são marcadas como aplicadas somente se todas as suas dependências também estiverem aplicadas. Linhas `failed` e `skipped` são relatadas como tentativas e não comprovam aplicação.

Para obter um snapshot JSON da tabela real, em uma sessão `psql` autorizada e conectada ao banco certo, execute a consulta abaixo. Redirecione o resultado para um arquivo local protegido, sem incluir outros resultados ou mensagens. Não exporte uma seleção parcial: ela pode ocultar colisões, drift ou dependências. O número `0` identifica o formato de exportação do ledger legado, que não possui versão própria; ele não altera a tabela nem representa um upgrade.

```sql
SELECT json_build_object(
  'ledger_version', 0,
  'tracking_schema', 'base',
  'rows', COALESCE(json_agg(json_build_object(
    'package_name', package_name,
    'filename', filename,
    'checksum', checksum,
    'status', status
  ) ORDER BY package_name, filename), '[]'::json)
)::text FROM base.ddl_migrations;
```

Por exemplo, usando as variáveis de conexão libpq já configuradas e um terminal com permissões adequadas:

```bash
umask 077
psql -X -q -A -t -v ON_ERROR_STOP=1 -c "SELECT json_build_object('ledger_version', 0, 'tracking_schema', 'base', 'rows', COALESCE(json_agg(json_build_object('package_name', package_name, 'filename', filename, 'checksum', checksum, 'status', status) ORDER BY package_name, filename), '[]'::json))::text FROM base.ddl_migrations;" > ledger.json
python3 scripts/ddl-history.py --dry-run --package base --schema base --history ledger.json
python3 scripts/test-ddl-history.py
```

O arquivo deve ser gerado novamente se o ledger mudar. A extração acima conecta ao banco para leitura; o comando Python é offline e não abre conexão. O schema precisa ser `base`, como no manifesto e no bootstrap atuais; outro valor é recusado. A opção `--package` aceita IDs qualificados e pode ser repetida, e `--manifest` permite escolher outro manifesto com caminhos relativos à raiz do repositório. A saída mostra `applied` ou `pending`, ID, versão, caminho, checksum, modo e capacidades, seguidos das tentativas. Um erro retorna código diferente de zero e não emite plano parcial.

Este é um diagnóstico estático de um snapshot fornecido: não verifica o schema físico, a completude ou a autenticidade da exportação, nem o estado atual do banco ou capacidades instaladas. Não altera o ledger, não aplica DDL, não adota migrations e não garante atomicidade nem protege contra concorrência. O aplicador legado continua independente e não consome esse plano; não use a saída como garantia de que um apply futuro ignorará arquivos já aplicados. Preserve e investigue registros ambíguos ou divergentes antes de qualquer mudança. Veja também [plano estático](ddl-plan.md).
