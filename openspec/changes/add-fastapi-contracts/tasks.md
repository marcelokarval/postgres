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

## 4. Wave 0.1 • provas por regra

- [ ] 4.1 [BR-ROUTES] Estabilizar operações v1. Implementar ou verificar a regra e registrar testes BR-ROUTES-OK e BR-ROUTES-EX em T0.
- [ ] 4.2 [BR-PAGE] Paginar com ordenação total. Implementar ou verificar a regra e registrar testes BR-PAGE-OK e BR-PAGE-EX em T0.
- [ ] 4.3 [BR-IDEM] Definir identidade de comando. Implementar ou verificar a regra e registrar testes BR-IDEM-OK e BR-IDEM-EX em T0.
- [ ] 4.4 [BR-ERROR] Padronizar erros HTTP. Implementar ou verificar a regra e registrar testes BR-ERROR-OK e BR-ERROR-EX em T0.
- [ ] 4.5 [BR-ASYNC] Expor operações longas. Implementar ou verificar a regra e registrar testes BR-ASYNC-OK e BR-ASYNC-EX em T0.
- [ ] 4.6 [BR-AUTH] Validar identidade antes do gateway. Implementar ou verificar a regra e registrar testes BR-AUTH-OK e BR-AUTH-EX em T2.
- [ ] 4.7 [BR-UOW] Controlar unidade transacional. Implementar ou verificar a regra e registrar testes BR-UOW-OK e BR-UOW-EX em T2.
- [ ] 4.8 [BR-MOCK] Isolar cenários de frontend. Implementar ou verificar a regra e registrar testes BR-MOCK-OK e BR-MOCK-EX em T2.
- [ ] 4.9 [BR-PARITY] Preservar semântica de resposta. Implementar ou verificar a regra e registrar testes BR-PARITY-OK e BR-PARITY-EX em T2.
- [ ] 4.10 [BR-MODULE] Separar transporte e persistência. Implementar ou verificar a regra e registrar testes BR-MODULE-OK e BR-MODULE-EX em T2.
- [ ] 4.11 [BR-PYSDK] Gerar cliente Python tipado. Implementar ou verificar a regra e registrar testes BR-PYSDK-OK e BR-PYSDK-EX em T0.
- [ ] 4.12 [BR-TSSDK] Gerar cliente TypeScript. Implementar ou verificar a regra e registrar testes BR-TSSDK-OK e BR-TSSDK-EX em T0.
- [ ] 4.13 [BR-DARTSDK] Gerar cliente Dart. Implementar ou verificar a regra e registrar testes BR-DARTSDK-OK e BR-DARTSDK-EX em T0.
- [ ] 4.14 [BR-GEN] Reproduzir geração dos três SDKs. Implementar ou verificar a regra e registrar testes BR-GEN-OK e BR-GEN-EX em T0.
- [ ] 4.15 [BR-STREAM] Retomar stream HTTP. Implementar ou verificar a regra e registrar testes BR-STREAM-OK e BR-STREAM-EX em T2.
- [ ] 4.16 [BR-LIMIT] Limitar taxa por escopo. Implementar ou verificar a regra e registrar testes BR-LIMIT-OK e BR-LIMIT-EX em T2.

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-fastapi-contracts --strict --no-interactive`.
