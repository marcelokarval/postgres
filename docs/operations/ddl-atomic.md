<!-- impact: ddl -->
# Aplicador atômico opt-in

`scripts/ddl-atomic.py` é um caminho novo e explícito; o instalador shell legado continua independente. O manifesto versionado é validado integralmente antes de abrir conexão, incluindo hashes, dependências e modo. O dry-run é offline e não requer driver:

```bash
python3 scripts/ddl-atomic.py --dry-run --package base
python3 scripts/test-ddl-atomic.py
```

Para aplicar em um destino previamente identificado e autorizado, instale psycopg 3 no ambiente de execução e configure as variáveis de conexão libpq `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` e um mecanismo seguro de autenticação. Depois execute, por exemplo:

```bash
python3 scripts/ddl-atomic.py --apply --package base --lock-timeout 10
```

`--package` aceita IDs qualificados repetidos; `--manifest` seleciona manifesto alternativo com caminhos relativos à raiz do repositório; `--schema` aceita somente `base`. A saída de erro é deliberadamente genérica para evitar exposição de credenciais ou texto SQL sensível. `--lock-timeout` limita a espera pelo lock em segundos. O instalador não verifica disponibilidade das capacidades declaradas pelo manifesto: confirme versão, extensões e privilégios antes de aplicar. Não use simultaneamente o instalador legado ou outros processos de migração: eles não participam deste lock.

O lock consultivo por banco é mantido durante a leitura do estado e todo o apply. A leitura de tracking falha fechada: falha de acesso não significa tabela ausente. Um banco vazio recebe o bootstrap e sua linha aplicada na mesma transação que cria o ledger. A presença do schema `base` sem tracking é ambígua e interrompe o processo. Um ledger legado existente precisa conter bootstrap comprovado; todos os registros são lidos e confrontados com o manifesto completo. Identidade histórica desconhecida ou ambígua, checksum divergente, dependência ausente e versão desconhecida recusam a operação antes de DDL mutante. Os registros legados aplicados e inequívocos são adotados sem reexecução; registros `failed` e `skipped` não comprovam aplicação.

O ledger próprio versão 1 usa `base.ddl_atomic_meta`, `base.ddl_atomic_applied` e `base.ddl_atomic_attempts`. Cada migration pendente, seu registro aplicado no ledger atômico e a linha `applied` em `base.ddl_migrations` compartilham uma transação, inclusive no bootstrap. Assim o instalador legado reconhece o sucesso numa execução posterior. Uma tentativa legada anterior com o mesmo checksum é atualizada para `applied`; checksum divergente aborta. A identidade de cada arquivo selecionado precisa ser inequívoca no manifesto completo segundo o par pasta final e nome do arquivo, pois é essa a identidade usada pelo instalador legado. Se um registro atômico não tiver correspondência aplicada no legado, o comando recusa o estado para investigação. Se falhar, ambos são revertidos e uma tentativa genérica é registrada em transação separada; caso até esse registro falhe, o comando interrompe. Uma falha no bootstrap anterior à criação do ledger não pode gerar tentativa persistida. Na retomada, o estado é relido sob o lock. Não registre segredos em arquivos SQL ou no histórico legado. Os bytes SQL validados ficam em memória até execução.

Este aplicador aceita apenas o modo `transactional` que o planejador atual suporta. O manifesto e seus arquivos são código confiável revisado: não inclua controle de transação, comandos psql ou operações que não possam rodar dentro de uma transação. Operações não transacionais exigem protocolo próprio e não são suportadas. O lock não coordena clientes que não o usam e não impede alterações manuais. O resultado T0 usa doubles Python e não comprova semântica real de PostgreSQL, concorrência entre processos, crash ou recuperação; a prova T2 em PG18 descartável permanece pendente. O pacote Prop4You permanece experimental.
