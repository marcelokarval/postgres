# Prova de commit e retomada de migrations

`scripts/test-atomic-pg18.py` exercita o instalador em um cluster PostgreSQL 18 temporário, exclusivo do teste, com conexão local e bancos separados para falha e concorrência. São usados o bootstrap do ledger e duas migrations transacionais sintéticas ordenadas; a primeira cria uma tabela e insere um registro, e a segunda insere outro registro e cria uma segunda tabela. Os efeitos não são idempotentes, de modo que uma execução duplicada causa erro ou altera a contagem esperada.

Na prova de falha, um trigger rejeita apenas a inserção do ledger atômico da segunda migration, após seu DDL e a escrita do ledger legado, antes do commit. O teste verifica que os efeitos e os registros da primeira permanecem, que os efeitos e registros da segunda foram revertidos e que existe uma tentativa de falha separada. Após remover a injeção, instala novamente e repete o apply: as duas migrations devem ter exatamente seus efeitos esperados e uma entrada por arquivo em cada ledger, com a tentativa de falha preservada.

Na prova concorrente, dois processos chegam ao mesmo banco enquanto um coordenador segura o advisory lock. Ao liberar o lock, ambos precisam concluir; o teste compara todos os caminhos e checksums do manifesto com os dois ledgers, verifica os efeitos das duas migrations e repete a instalação. Isso cobre os cenários de aceite e exceção de DDL-B no contexto dessas migrations sintéticas transacionais. A prova não cobre operações não transacionais, queda do servidor durante commit ou pacotes completos de produção.

Execute com as ferramentas de PostgreSQL 18 (`initdb` e `pg_ctl`) no `PATH`, Python e `psycopg` instalados, como usuário sem privilégios de root:

```bash
python3 scripts/test-atomic-pg18.py -v
```

O teste cria e encerra seu próprio cluster e não aceita destino externo. A execução bem-sucedida é evidência local dos cenários exercitados; não representa, por si só, aceite de todas as regras ou tarefas da mudança OpenSpec.
