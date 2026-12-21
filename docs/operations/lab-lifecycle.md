<!-- impact: ddl -->
# Teste do ciclo de vida do laboratório

`scripts/test-lab-lifecycle.py` cria e encerra seu próprio cluster PostgreSQL 18 temporário, com senha aleatória e autenticação SCRAM. Ele requer a porta local `127.0.0.1:54318` livre: se estiver ocupada, falha sem conectar ao serviço existente. Os bancos de controle e alvo e seus marcadores são criados somente nesse cluster. O processo não encerra conexões de terceiros e encerra somente o cluster que iniciou.

O teste verifica recusa sem `--reset`, recusa de marcadores divergentes no controle e no alvo, recusa com conexão ativa e preservação da tabela sentinela. Também verifica o reset do alvo marcado, sua recriação vazia com marcador e a limpeza posterior, mantendo o banco de controle. O teste offline `scripts/test-ddl-lab-guard.py` complementa a cobertura com doubles, argumentos e verificação da ordem dos comandos.

Exemplo reproduzível em Linux x64, com Node/npm e Python 3 disponíveis:

```bash
npm install --prefix /tmp/pg13 @embedded-postgres/linux-x64@18.4.0-beta.17 --no-audit --no-fund
python3 -m pip install --target /tmp/pg13/python 'psycopg[binary]==3.3.10'
python3 scripts/test-ddl-lab-guard.py
PATH=/tmp/pg13/node_modules/@embedded-postgres/linux-x64/native/bin:$PATH PYTHONPATH=/tmp/pg13/python python3 scripts/test-lab-lifecycle.py
```

O pacote npm fornece `initdb` e `pg_ctl`, mas não `psql`. O teste gera um adaptador temporário e restrito com psycopg 3 para a chamada específica do guard; ele executa as instruções conhecidas separadamente em autocommit e não pretende reproduzir o cliente `psql` inteiro. A credencial e o adaptador são removidos junto ao diretório temporário. Se a inicialização ou o teste falhar, consulte a saída; não redirecione o guard a uma instância compartilhada.

Esta é evidência local para a tarefa 3.2, com PostgreSQL genérico e adaptador, e não certifica T2, concorrência com terceiros, paridade da imagem nem as provas completas de manifesto. O procedimento operacional de provisionamento está em [ddl-lab-guard.md](ddl-lab-guard.md).
