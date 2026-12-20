<!-- impact: contracts -->
# Exemplo de contrato FastAPI: mock Wave 2A

Este exemplo sintético exercita a fachada HTTP e não acessa PostgreSQL. O snapshot `examples/fastapi/openapi.json` é uma proposta versionada para revisão, não comprovação de aprovação ou de paridade com PG18. O 202 é simulado em memória; não implica job, despacho ou persistência duráveis. A [trilha de SDKs 2A](sdk-2a.md) tem geração e provas próprias contra este mock. SSE, gateway real, transação, RLS, TTL e reconciliação de idempotência permanecem pendentes.

## Executar e verificar

Na raiz do repositório, com Python 3.12 e dependências disponíveis:

```sh
python3 -m venv /tmp/fastapi-contract-venv
/tmp/fastapi-contract-venv/bin/pip install -r examples/fastapi/requirements.txt
/tmp/fastapi-contract-venv/bin/python -m unittest discover -s examples/fastapi/tests -v
/tmp/fastapi-contract-venv/bin/python examples/fastapi/scripts/openapi.py
cd examples/fastapi
/tmp/fastapi-contract-venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000
```

Use `Authorization: Bearer mock-a` ou `mock-b` para os respectivos workspaces; `mock-a-read` permite somente leitura e `mock-none` não possui permissões. Essas credenciais públicas são dados de teste, não autenticação confiável. O processo recusa iniciar com `APP_ENV=production` ou `APP_ENV=prod`. Nunca publique esse servidor ou use-o para dados reais.

A criação usa `POST /v1/items`, corpo `{"name":"Exemplo"}` e `Idempotency-Key` obrigatória. No mock, a chave é identificada por principal, workspace e operação e fica em memória até reset ou término do processo; mesma intenção reproduz o resultado, intenção diferente retorna 409. O campo `metadata` aceita texto ou null, e sua omissão na entrada equivale a null; a saída sempre contém `metadata`, inclusive quando null. `GET /v1/items` aceita `limit`, `name` e `cursor`; o cursor codifica versão, workspace, filtro e última ordenação `(created_at, public_ref)` e não é uma credencial nem deve ser interpretado por clientes. A leitura é atual, não snapshot: mutações concorrentes podem alterar as páginas. As fixtures podem conceder acesso de leitura explícito a outro workspace; acesso global ou organizacional não está implementado e é negado por padrão.

`GET /v1/items/{public_ref}` e `GET /v1/operations/{public_ref}` retornam 404 com mesmo código e mensagem para referência ausente ou oculta. Cada requisição recebe um `request_id` próprio. Falha de consulta é 503, nunca lista vazia ou 404. `POST /v1/items/{public_ref}/enrich` responde 202 com `Location` para a operação simulada pendente. Erros têm `code`, `message` e `request_id`; falhas inesperadas são sanitizadas.

Cada `create_app()` recebe uma instância isolada e reproduz três itens no workspace A e um no B, com referências e relógios fixos. Nos testes, `MockGateway.reset()` reinicia **apenas a instância local**, e `delay` e `unavailable` injetam atraso e falha; não existe endpoint HTTP de reset ou de configuração de falha. Itens novos têm relógio real; os dados iniciais são determinísticos. O catálogo versionado `examples/fastapi/fixtures.json` compõe cenários e é validado na inicialização; os testes instalam cenários em instâncias isoladas. Itens inativos permanecem visíveis, excluídos ficam ocultos e a restauração interna os retorna inativos. Relações são consultadas apenas por método interno de teste: alvo oculto ou ausente resulta em null, indisponibilidade em 503; nenhuma rota HTTP de relação ou restauração é exposta. O mock não comprova essas regras em SQL nem concorrência entre processos.

O comando de verificação compara todo o OpenAPI gerado com o snapshot e mostra diff com operação/campo quando diverge. Após revisão explícita da mudança contratual, gere o candidato com `python examples/fastapi/scripts/openapi.py --write` e revise o diff; a geração não concede aprovação por si só. O comparador detecta qualquer mudança, inclusive compatível, e não classifica compatibilidade. Os testes são T0 locais; não estabelecem os requisitos T2 nem encerram a Wave 2A ou a mudança OpenSpec.
