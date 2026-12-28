# Decodificação lógica com wal2json em PG18

<!-- impact: infra governance -->

Este guia é para operadores e agentes que executam ou diagnosticam as provas PG18. A partir do PostgreSQL 18.6, `output_plugin_libraries` restringe os plugins de saída de decodificação lógica. As configurações PG18 deste repositório incluem `pgoutput, test_decoding, wal2json`: os dois primeiros permanecem disponíveis e somente `wal2json` é acrescentado. As versões legadas não recebem essa configuração PG18.

O ajuste cobre o cluster pgTAP gerado por `nix/checks.nix`, o cluster usado por pg_regress em `nix/tools/run-server.sh.in` e a configuração da imagem de `Dockerfile-18`. O loop pgTAP para PG18/`wal2json` usa `psql -X -v ON_ERROR_STOP=1` e falha explicitamente em erro SQL. O mapa explícito Docker contém 11 bibliotecas, incluindo `wal2json.so`. O ajuste não altera `shared_preload_libraries`: `wal2json` é um plugin de saída, não uma biblioteca de preload. A configuração proposta não prova que a biblioteca está presente ou carregável no pacote ou na imagem.

## Diagnóstico e prova

No [run 50983548337](https://github.com/marcelokarval/postgres/actions/runs/50983548337), PR #18, SHA `e9e42bb717a1982df6f33c656558201bf46646ea`, pg_regress terminou com 49 de 50 testes aprovados. O erro `wal2json library may not be used as an output plugin` impediu a criação do slot; erros seguintes sobre slot ausente foram consequência. No pgTAP, o erro ficou no `debug.log` e a fase continuou porque o `psql` rodava sem `ON_ERROR_STOP`. Docker ficou skipped. Consulte o [guia de ações](../governance/pg18-actions.md) para o limite da evidência.

No SHA e ambiente alvo, confirme primeiro a versão e `SHOW output_plugin_libraries`, depois a presença e o carregamento efetivo da biblioteca. Execute os checks full e slim e a prova Docker de acordo com [ações PG18](../governance/pg18-actions.md). O smoke `scripts/smoke-pg18-full-parity.sh` verifica a lista, cria um slot lógico temporário com nome exclusivo, emite e lê uma mensagem transacional usando `wal2json` e confirma que o slot foi removido. Execute-o somente em ambiente isolado autorizado; veja os requisitos e parâmetros do próprio script. Um arquivo `.so`, um control ou `CREATE EXTENSION` isoladamente não comprovam decodificação funcional.

Verifique o código de saída e os logs de cada etapa, incluindo pgTAP, pg_regress e Docker; registre SHA, variante, versão, ambiente e resultado. Falha de pacote, plugin ausente, configuração divergente, erro SQL, skip, timeout ou falta de runner bloqueiam a prova correspondente. Não remova slots de outras sessões nem substitua a execução real por uma simulação. Esta correção e os testes estáticos não equivalem a aprovação de CI, paridade T2 ou promoção da imagem.
