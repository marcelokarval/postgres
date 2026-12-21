<!-- impact: operations -->
# Protótipo isolado do adaptador FastAPI

`examples/fastapi/adapter_pool.py` prepara a tarefa 2.2: reutiliza routers e modelos do mock, injeta pool no lifespan e executa `base.set_local_context` parametrizado na mesma conexão e transação que a fachada injetada. Commit termina antes da resposta; erro ou cancelamento anterior causa rollback. Falha durante commit tem resultado incerto: a conexão é descartada e a resposta não afirma rollback nem repete o comando. Reconciliação por identidade ainda precisa de persistência e autorização reais.

A interface de pool é um protocolo local inspirado em pool assíncrono (`open`, `close`, `connection`); a fachada recebe conexão e operação e precisa ser implementada contra funções SQL reais. Não há driver, DSN, conexão, autenticação real ou DDL neste protótipo. `create_adapter_app` usa explicitamente o aplicativo e tokens sintéticos de desenvolvimento: **não executar em produção**. `enrich` retorna 503 porque não existe despacho durável. Somente a constraint pública nomeada de idempotência é mapeada para 409; erros inesperados são sanitizados, indisponibilidade vira 503. O nome da constraint é hipotético e deve ser ratificado junto à futura fachada SQL, antes de uso real. O gerenciamento de transações e descarte do driver real ainda deve ser verificado, inclusive comportamento do context manager do pool. Uma falha na devolução da conexão após commit confirmado é mapeada genericamente como erro; este protótipo não fornece classificação ou reconciliação específica para esse caso. Falha parcial na abertura tenta fechar o pool e preserva o erro original, mesmo se o fechamento também falhar. O OpenAPI comum lista 500 e 503; a compatibilidade com operações reais continua pendente.

Rode os testes locais com as dependências de `examples/fastapi/requirements.txt` instaladas:

```sh
python -m unittest discover -s examples/fastapi/tests -p 'test_adapter_pool.py' -v
```

Os doubles verificam ciclo do pool, ordem transacional, rollback, isolamento de contexto, erros e sequências HTTP compartilhadas com o mock. São evidências locais sintéticas, não demonstram comportamento de driver, conexão PG18, RLS, concorrência real, recuperação de commit incerto ou paridade T2. Permanecem abertas a integração 2B, as provas com SDKs e a conclusão da change.
