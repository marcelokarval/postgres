# Karval PGlite: laboratório local T1

<!-- impact: lab -->

O pacote `packages/karval-pglite` fornece uma base sintética persistente por tarefa, servida em TCP `127.0.0.1` por porta dinâmica com no máximo um cliente. É laboratório, não imagem PostgreSQL de produção nem prova de paridade T2. O socket Unix foi recusado com `EPERM` neste ambiente; o teste utiliza o protocolo PostgreSQL sobre TCP local.

## Uso

Requer Node **24.24.0**, npm e um workspace local confiável por tarefa. Não exponha a porta nem coloque dados reais: o servidor local não oferece uma fronteira de segurança entre usuários locais. Exemplo, na raiz do repositório:

```bash
cd packages/karval-pglite
npm ci
node lab.mjs init /caminho/para/worktree tarefa-123
node lab.mjs serve /caminho/para/worktree tarefa-123
# O JSON informa socket: 127.0.0.1:PORTA; Ctrl-C encerra o serviço.
node lab.mjs teardown /caminho/para/worktree tarefa-123
```

O diretório fica em `WORKSPACE/.karval-pglite/TAREFA`, criado exclusivamente com marcador de posse e modo privado. Os nomes de tarefa aceitam letras, números, hífen e sublinhado; não aceitam caminhos. Inicialização não substitui laboratório existente. Sob o lock, o marcador começa em `initializing` e só passa a `ready` após o seed e o fechamento do banco; `serve` recusa estados incompletos. Um laboratório com marcador `initializing` pode ser removido com teardown quando não estiver ativo. O teardown exige marcador válido, diretório real dentro do workspace informado e um lock exclusivo; recusa laboratório ativo ou sem marcador. Não execute com workspace controlado por usuário hostil. Se o processo morrer abruptamente, o diretório `active` pode permanecer; confirme que nenhum processo usa o laboratório antes de removê-lo manualmente. A limpeza destrói os dados daquele laboratório.

O perfil padrão `core` carrega pgcrypto; `vector` adiciona pgvector. Para ambos, passe o mesmo perfil a `init` e `serve`, por exemplo `node lab.mjs init /caminho/para/worktree tarefa-123 vector`. O seed SQL sintético, hash, versões e perfis estão em `manifest.json`; integridades npm estão no lockfile, cujo hash é verificado ao iniciar. Execute `npm ci` para conferir o lockfile antes de usar. Um manifesto ou perfil divergente impede servir uma base existente: faça teardown após preservar o que for necessário e inicialize de novo. Para copiar um laboratório fechado e restaurá-lo em outra tarefa:

```bash
node lab.mjs snapshot /caminho/para/worktree tarefa-123 core /caminho/novo/snapshot
node lab.mjs init /caminho/para/outro-worktree tarefa-456 core /caminho/novo/snapshot
```

O diretório de snapshot deve ser novo e ficar fora dos laboratórios. O marcador associa a cópia ao manifesto e perfil e inclui hash dos arquivos. `init` confere a identidade e o hash antes da cópia; se incompatível, danificado ou ausente, descarta a cópia e reconstrói o seed, informando `source: seed` e o motivo. Uma cópia válida informa `source: snapshot`. Snapshots são locais e apenas para dados sintéticos; não são backup ou prova de restore PG18.

A fixture é um asset próprio deste pacote; a extensão pgmq, pgjwt, o DDL base da plataforma e outros plugins não são instalados. O carregamento verifica e registra a composição de preload; falhas e limitações exigem PG18 real. Veja [assets e preload](karval-assets.md). A instalação de pgcrypto/pgvector não constitui declaração de suporte integral dessas extensões. Não há credenciais nem dados reais no seed.

## Provas locais e limites

```bash
cd packages/karval-pglite
python3 -m venv .venv
.venv/bin/pip install -r requirements-test.txt
PATH="$PWD/.venv/bin:$PATH" npm test
```

Em ambiente local com Node 24.24.0, PGlite 0.5.17, socket 0.2.20 e Psycopg 3.2.13, os testes exercitaram duas instâncias e portas distintas, seed idêntico, criação do mesmo UUID em ambas, reinicialização e persistência conferida por Psycopg, recusa de marcador incompleto e de teardown ativo/sem marcador e limpeza apenas da própria instância. Pelo socket TCP, Psycopg executou prepared statements e parâmetros, UUID, JSONB e timestamptz, commit, rollback e erro de chave duplicada. O teste offline também iniciou o perfil vector, sem validar suas operações. Os cenários nomeados `BR-ISOLATE-OK/EX`, `BR-SEED-OK/EX`, `BR-SOCKET-OK/EX` e `BR-LABEARLY-OK/EX` executam em T1. O teste Psycopg de cancelamento observa que a consulta continua após o pedido; essa operação fica `REQUIRES_PG18` e deve ser provada em T2. A matriz de capacidades completa permanece pendente. Concorrência, locks, workers, scheduler, restore, I/O e desempenho exigem PG18 real; comparações T2, imagens por digest e paridade ainda não foram realizadas. O pacote não altera a classificação geral da [matriz exploratória](capability-matrix.md).
