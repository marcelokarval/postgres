# Preparação offline do adaptador FastAPI

O protótipo `examples/fastapi/adapter_pool.py` usa um pool e uma fachada injetados. Não instala um driver nem implementa a fachada SQL de produto. A identidade do exemplo é mock; o aplicativo recusa ambiente de produção. Cada chamada aceita abre uma transação, configura o contexto parametrizado na mesma conexão e confirma antes de retornar. O endpoint de enriquecimento continua indisponível: não há intenção nem despacho durável.

Falha antes do commit exige rollback. Se o rollback falha, a conexão é descartada; se o descarte falha ou é cancelado, o pool inteiro é bloqueado e fechado como melhor esforço. Uma falha ou cancelamento durante o commit deixa o resultado incerto e exige descarte, sem replay automático. Falha ao devolver uma conexão após commit bloqueia o pool e retorna indisponibilidade. A operação conserva seu erro original se a limpeza também falhar; cancelamento recebido durante rollback, descarte, fechamento do pool ou devolução da conexão prevalece sobre um erro comum e é propagado. O fechamento por bloqueio é tentado uma vez, mesmo quando é cancelado. Um checkout que esperava enquanto o pool foi bloqueado verifica novamente o estado antes de executar SQL.

Os doubles locais verificam sucesso e reuso, identidade e contexto em chamadas concorrentes, falhas de operação, rollback, descarte, commit e devolução, além de cancelamento e bloqueio do pool. Execute sem serviços externos:

```sh
python -m unittest discover -s examples/fastapi/tests -p test_adapter_pool.py -v
```

Esses testes não demonstram isolamento transacional real, segurança de RLS, comportamento do Psycopg/pool, paridade com PG18, nem resolução de commit incerto. O aceite integrado e a tarefa 2.2 permanecem pendentes de implementação e evidência em ambiente apropriado.
