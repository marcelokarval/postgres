# Matriz exploratória de capacidades PGlite / PG18

Esta matriz é uma fotografia de exploração, não aceite, catálogo de suporte nem prova de paridade. O pacote interno Karval PGlite e suas sondas são propostos em [agent-labs](../../openspec/changes/add-pglite-agent-labs/specs/agent-labs/spec.md). A classificação formal é por teste, requisito, runtime e versão: SUPPORTED somente após prova aprovada, REQUIRES_PG18 quando o teste requer PG18 real, NOT_NEEDED quando justificado e UNVERIFIED quando falta prova. Instalação isolada não torna uma capacidade SUPPORTED.

## Ensaio local

O experimento em `/tmp/lab18` usou PGlite 0.5.17, que reportou PostgreSQL 18.7 em wasm32, e cópia do `database/ddl/base/0002_extensions.sql`. Foram registradas 14 instalações/presenças e 16 indisponibilidades das 30 extensões consultadas. Esta contagem descreve apenas o ambiente e o script ensaiados. O PGlite 0.6.3 foi identificado no levantamento como PG19 e não é candidato equivalente a PG18; essa identificação não é prova de compatibilidade nem resultado de paridade. Os arquivos temporários não são artefatos duráveis ou reprodução garantida.

O ensaio reuniu plugins e substituiu o pacote PGMQ por bundle SQL próprio com pgmq 1.11.1 e pgjwt 0.2.0. Adaptou a inicialização para consolidar `pg_stat_statements,pg_repack,pgaudit,hypopg` em `shared_preload_libraries`; o ajuste deve ser reproduzido e validado, inclusive conflitos e falhas, antes de integrar o pacote interno. O resultado observado inclui UUIDv7, consultas de vector e PostGIS, operação simples de pgmq (create/send/read/archive), pgTAP e hypopg. São sondas pontuais, não cobertura das extensões, de segurança ou de comportamento concorrente. O teste de `hashids.encode` falhou por schema inexistente, enquanto `id_encode(1001)` retornou resultado; não inferir equivalência de API.

O pacote exploratório fixou `@electric-sql/pglite` 0.5.17; hypopg, pg_partman, pg_repack, pgaudit e plpgsql-check 0.0.10; pg_hashids, pgtap e pgvector 0.0.18; pgmq 0.0.15; postgis 0.2.17. Esses são números de pacotes npm, distintos das versões SQL abaixo; o pacote PGMQ npm não foi utilizado na combinação final. A versão Node, hashes e licenças dos assets e integridade da composição devem ser capturados no manifesto reproduzível antes de qualquer aceite.

## Resultado por extensão

Versões do fork abaixo são entradas elegíveis para PG18 em [versions.json](../../nix/ext/versions.json), não comprovação da versão instalada na imagem. `—` indica ausência de entrada explícita nesse arquivo. A versão exploratória é a reportada por `pg_extension`; indisponível significa erro 0A000 no experimento. Todas as capacidades permanecem **UNVERIFIED** até prova por teste; quando uma operação exigir recurso ausente em T1, aplicar REQUIRES_PG18 e comprovar em T2.

| Extensão | PGlite 0.5.17 exploratório | Fork PG18 em versions.json |
| --- | --- | --- |
| http | Indisponível | 1.6.1 |
| hypopg | 1.4.4 | 1.4.1 |
| index_advisor | Indisponível | 0.2.0 |
| pg_cron | Indisponível | 1.6.7 |
| pg_graphql | Indisponível | 1.6.1 |
| pg_hashids | 1.3 | 1.3.0-cd0e1b31d52b394a0df64079406a14a4f7387cd6 (rev cd0e1b31d52b394a0df64079406a14a4f7387cd6) |
| pg_jsonschema | Indisponível | 0.3.4 |
| pg_net | Indisponível | 0.20.3 |
| pg_partman | 5.5.0 | 5.3.1 |
| pg_repack | 1.5.3 | 1.5.2 |
| pg_stat_monitor | Indisponível | 2.0 (rev 2.3.2) |
| pg_stat_statements | 1.12 | — |
| pg_tle | Indisponível | 1.5.2 |
| pgaudit | 18.0 | 18.0 |
| pgcrypto | 1.4 | — |
| pgjwt | 0.2.0 | 0.2.0 (rev f3d82fd30151e754e19ce5d6a06c71c20689ce3d) |
| pgmq | 1.11.1 | 1.11.1 |
| pgroonga | Indisponível | 4.0.6 |
| pgroonga_database | Indisponível | — |
| pgrouting | Indisponível | 3.4.1 |
| pgsodium | Indisponível | 3.1.8 |
| pgtap | 1.3.5 | 1.3.3 |
| plpgsql_check | 2.10 | 2.8 (rev 2.8.11) |
| postgis | 3.6.2 | 3.6.3 |
| rum | Indisponível | 1.3 (rev 1.3.15) |
| supabase_vault | Indisponível | 0.3.1 |
| uuid-ossp | 1.1 | — |
| vector | 0.8.7 | 0.8.2 |
| wal2json | Indisponível | 2.6 |
| wrappers | Indisponível | 0.6.1 |

## Provas pendentes

- Fixar Node, engine PG18, plugins, lockfile e integridade de assets, registrar origem e licença dos SQL próprios e disponibilizar procedimento reproduzível; validar composição de preload com todos os plugins.
- Construir manifesto por teste com versão e hash de engine, extensões, configuração, DDL e fixtures, além da imagem PG18 por digest; executar as mesmas entradas em T1 e T2 e comparar resultados e classes de erro. Diferenças de versão exigem análise explícita e não autorizam alterar SQL de produção para mascará-las.
- Exercitar isolamento por tarefa, posse de diretório e porta, limpeza segura, fixtures sintéticas e invalidação de snapshots, além do protocolo Psycopg. Não há evidência aqui de execução dessas provas.
- Locks, concorrência, workers, scheduler, restore, I/O e desempenho permanecem sujeitos a PG18 real; ausência de evidência T2 mantém o aceite aberto. A imagem real e as extensões precisam de sondas funcionais próprias.
