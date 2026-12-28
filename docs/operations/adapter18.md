<!-- impact: contracts governance -->
# Preparação offline do adaptador FastAPI 2.2

A preparação usa `examples/fastapi/adapter_pool.py` e doubles locais; não conecta ao PostgreSQL, não inicia serviço e não constitui aceite de integração ou prova T2. `create_adapter_app` usa identidades sintéticas e recusa ambiente de produção. A fachada SQL, autenticação e despacho durável continuam pendentes; `enrich` responde 503. O 409 por constraint `item_idempotency_intent_key` é uma hipótese pública que precisa ser ratificada na fachada real; outras constraints e erros inesperados são sanitizados.

O lifespan abre e fecha um pool. Cada operação inicia transação, chama `base.set_local_context(actor_id, tenant_id, request_id, actor_role)` parametrizada na mesma conexão e invoca a fachada antes do commit. A ordem corresponde a `database/ddl/base/0003_base_schemas_roles_context.sql`: os parâmetros são texto e o efeito é local à transação; valores nulos não limpam configurações anteriores. Os valores aqui derivam exclusivamente do principal sintético autorizado e do ID da requisição, com papel fixo `authenticated`; não são implementação de validação de claims reais. O contrato real precisa demonstrar conexão limpa no checkout e ausência de estado de sessão anterior, pois o helper não limpa contexto de sessão preexistente.

Antes do commit, erro ou cancelamento causa tentativa de rollback. Falha no rollback descarta a conexão; falha no descarte marca o pool indisponível antes de tentar fechá-lo e impede novos checkouts pelo adaptador. Durante commit, erro ou cancelamento torna o resultado incerto: descarta-se a conexão, sem afirmar rollback nem repetir a operação. Se o commit foi confirmado mas a devolução da conexão falha, retorna-se 503 e bloqueia-se o pool; o efeito pode existir. Em ambos os casos o cliente precisa reconciliar por identidade autorizada antes de repetir uma escrita. Essa reconciliação ainda não está implementada.

O pool injetado deve devolver apenas conexões limpas, não reutilizar conexão fechada, não suprimir exceções da operação e garantir isolamento de checkouts concorrentes. O estado de bloqueio é compartilhado por gateways de um mesmo lifespan, mas não cancela operações já em curso. Fechamento de pool e descarte efetivos, inclusive cancelamento repetido e falha do próprio driver, precisam de validação com o pool real; o double não prova essas garantias. Reiniciar um lifespan cria outro pool e não resolve uma transação cujo resultado seja desconhecido.

Execute com as dependências de `examples/fastapi/requirements.txt`:

```sh
python -m unittest discover -s examples/fastapi/tests -p 'test_adapter_pool.py' -v
```

Os testes cobrem ciclo do pool, ordem e contexto, sucesso e erros HTTP em ambos os modos simulados, cancelamento, falha de rollback/descarte, erro na devolução e bloqueio de reutilização insegura. Não demonstram RLS, isolamento concorrente real, durabilidade, driver PG18 ou reconciliação; as provas 2B e de SDKs seguem separadas e pendentes.
