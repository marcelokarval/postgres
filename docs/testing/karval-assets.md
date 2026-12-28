# Assets e preload do laboratório Karval PGlite

<!-- impact: lab -->

`packages/karval-pglite/manifest.json` identifica a fixture SQL sintética por caminho, origem, versão, licença PostgreSQL e SHA-256. Antes de abrir a base, o laboratório verifica esses metadados e o conteúdo; arquivo ausente, fora de `assets` ou alterado interrompe a inicialização. Após aplicação do SQL, a saída de `init` registra identidade e resultado. Não há assets pgmq ou pgjwt: eles não são carregados nem há suporte inferido para eles.

Node, dependências diretas e lockfile são fixados. `npm ci` verifica a integridade dos pacotes baixados; o laboratório confere o hash do lockfile, os pins, as entradas de integridade e as versões instaladas. A checagem de versão instalada não recalcula a integridade de todos os arquivos já instalados; use instalação limpa com `npm ci` em ambiente confiável. O pacote é privado e serve apenas ao laboratório T1; não substitui a imagem PG18.

A composição de preload usa as solicitações dos `setup` dos plugins, ordena os plugins e preserva nomes únicos. Nomes inválidos e conflitos são recusados; depois de abrir a base, `SHOW shared_preload_libraries` verifica as solicitações. Falhas bloqueiam o laboratório; capacidades que não carregam exigem prova em PG18 real (REQUIRES_PG18). Se o PGlite falhar durante a inicialização com preload solicitado, o erro registra os nomes e REQUIRES_PG18, preservando a causa original; como o erro do PGlite pode ser genérico, isso não identifica a causa da falha. A configuração default core/vector não solicita bibliotecas de preload. A prova T1 solicitou explicitamente `pgcrypto` em conjunto com `pg_stat_statements`, verificou ambos no parâmetro e executou funções de cada um, inclusive após reiniciar uma base persistente.

No PGlite **0.5.17**, múltiplos nomes produzidos normalmente pelos plugins são gravados sem aspas no `postgresql.conf` e o servidor falha com erro de sintaxe perto da vírgula. O adaptador reúne nomes restritos a identificadores simples e entrega a união entre aspas como um único valor na última inicialização de plugin. Este contorno depende da versão fixada e deve ser revalidado ao atualizar o engine. `pg_textsearch` e `auto_explain` não foram validados por essa prova. Preload e configuração do laboratório não provam workers, concorrência ou paridade T2.

Para executar as provas específicas, após `npm ci`, use `node --test test/assets.test.mjs`. Consulte [o guia do laboratório](karval-pglite.md) para isolamento, socket e demais limites.
