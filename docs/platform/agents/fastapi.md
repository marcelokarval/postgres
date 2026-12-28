# FastAPI e contrato

[OpenAPI](../../../openspec/changes/add-fastapi-contracts/specs/fastapi-contracts/spec.md) é contrato público; FastAPI transporta requisições e não é fonte de invariantes persistentes. Use [contrato sintético](templates/contrato.md).

- [ ] Definir versão, autenticação, autorização, entrada, saída e erros sem duplicar regra de domínio.
- [ ] Testar validação positiva e negativa, isolamento de tenant, erros e compatibilidade do contrato; nunca chamar provider real na prova local.
- [ ] Diferenciar mock e SDKs testados em T0 da integração real T2. `202` e eventos reais exigem prova integrada; não inferi-los de mock.
