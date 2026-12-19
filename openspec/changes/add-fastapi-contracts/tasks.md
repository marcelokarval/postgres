# Wave 2 • API e contratos

Pré-requisitos de integração — make-ddl-installs-atomic, enforce-domain-invariants. Ver [protocolo de execução](../../README.md).

## 1. API-A Contrato estável

- [ ] 1.1 Definir schemas de entrada, resposta, 401/403/404/409/422, Idempotency-Key e exemplo de operação 202 separado.
- [ ] 1.2 Exportar snapshot determinístico e testar diff incompatível e repetição do POST.
- [ ] 1.3 Comprovar os dois cenários API-A e anexar evidência de que POST /v1/items retorna 201 com public_ref e a listagem permite continuar por cursor.

## 2. API-B Mock e runtime

- [ ] 2.1 Criar fixtures isoladas com atraso, falha e reset por teste e injeção de dependências.
- [ ] 2.2 Implementar pool por lifespan, base.set_local_context, rollback, mapeamento de erros e testes comuns nos dois modos.
- [ ] 2.3 Comprovar os dois cenários API-B e anexar evidência de que sucesso, vazio, paginação e conflito obedecem aos mesmos schemas e códigos.

## 3. API-C SDKs reproduzíveis

- [ ] 3.1 Fixar versões e comandos em examples/fastapi/scripts/ e documentar o consumo pelos agentes.
- [ ] 3.2 Compilar e testar os três clientes contra mock e PG18 via API com o mesmo conjunto de fixtures.
- [ ] 3.3 Comprovar os dois cenários API-C e anexar evidência de que os SDKs compilam e fazem uma consulta com cursor sem alterações manuais.

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-fastapi-contracts --strict --no-interactive`.
