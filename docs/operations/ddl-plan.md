<!-- impact: ddl -->
# Plano estático de DDL

O manifesto [manifest.json](../../database/ddl/manifest.json) identifica os pacotes base e Prop4You, incluindo seus subpacotes experimentais. Cada pacote possui ID qualificado, versão, dependências, capacidades e arquivos; cada arquivo declara SHA-256, dependências, capacidades e modo transacional. O primeiro arquivo da base está marcado como bootstrap do tracking. As dependências entre arquivos permitem intercalar subpacotes sem usar nomes de diretório como identidade. A ordem intra-pacote e as dependências declaradas no SQL estão refletidas no manifesto. `postgresql-18` e `postgis` são declarações de capacidade, não uma verificação do servidor.

```bash
python3 scripts/ddl-plan.py --package base
python3 scripts/ddl-plan.py --package prop4you/leadfinder_group
python3 scripts/ddl-plan.py --package prop4you/matrix --package prop4you/leadfinder
python3 scripts/test-ddl-plan.py
```

A saída mostra ID e versão, caminho qualificado, hash, modo, capacidades e bootstrap, em ordem determinística de dependência. O comando lê arquivos locais e não abre conexão. Ele valida todo o manifesto antes de imprimir, inclusive dependências desconhecidas ou cíclicas, IDs e caminhos duplicados, arquivos ausentes, hashes diferentes, modo não suportado, bootstrap e schema de tracking incompatível. Um manifesto alternativo pode ser passado com `--manifest`; os caminhos sempre são relativos à raiz do repositório. Após mudança legítima de SQL, revisar dependências e atualizar o hash no manifesto junto com a mudança; isso não autoriza alterar uma migration já aplicada.

Este é um planejador estático separado: o aplicador atual não consome o manifesto e mantém seu comportamento anterior. O plano não lê ledger, não identifica histórico legado, não verifica capacidades instaladas e não aplica nem garante atomicidade. A validação de histórico, `--schema`, integração ao aplicador, concorrência e provas em PostgreSQL permanecem trabalho futuro. O modo transacional é uma declaração para planejamento, não prova de execução em PG18. O pacote Prop4You continua experimental. Consulte o [índice operacional](README.md) para os demais procedimentos.
