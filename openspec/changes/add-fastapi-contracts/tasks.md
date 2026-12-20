# Waves 2A e 2B • API e contratos

Wave 2A (contratos/mock/SDK) pode iniciar após governança. Wave 2B (aceite real) depende de make-ddl-installs-atomic, enforce-domain-invariants, harden-pg18-distribution e entrega de runtime da Wave 3. Ver [protocolo de execução](../../README.md).

## 1. API-A Contrato estável

- [x] 1.1 Wave 2A: Definir schemas de entrada, resposta, 401/403/404/409/422, Idempotency-Key e exemplo de operação 202 separado.
- [x] 1.2 Wave 2A: Exportar snapshot determinístico e testar diff incompatível e repetição do POST.
- [ ] 1.3 Wave 2B: Comprovar os dois cenários API-A e anexar evidência de que POST /v1/items retorna 201 com public_ref e a listagem permite continuar por cursor.

## 2. API-B Mock e runtime

- [x] 2.1 Wave 2A: Criar fixtures isoladas com atraso, falha e reset por teste e injeção de dependências.
- [ ] 2.2 Wave 2B: Implementar pool por lifespan, base.set_local_context, rollback, mapeamento de erros e testes comuns nos dois modos.
- [ ] 2.3 Wave 2B: Comprovar os dois cenários API-B e anexar evidência de que sucesso, vazio, paginação e conflito obedecem aos mesmos schemas e códigos.

## 3. API-C SDKs reproduzíveis

- [ ] 3.1 Wave 2A: Fixar versões e comandos em examples/fastapi/scripts/, gerar/compilar os três SDKs, testar contra mock e registrar marco 2A com snapshot e provas T0 por cenário de existência, escopo, ciclo, catálogo de fixtures, validação Pydantic, regeneração sem divergências e demais casos do manifesto 3.1. Repetir a integração em 2B.
- [ ] 3.2 Wave 2B: Testar novamente os três clientes contra mock e PG18 via API com o mesmo conjunto de fixtures e provas 202/SSE.
- [ ] 3.3 Wave 2B: Comprovar os dois cenários API-C e anexar evidência de que os SDKs compilam e fazem uma consulta com cursor sem alterações manuais.

## 4. Wave 0.1 • provas por regra

- [ ] 4.1 [BR-ROUTES] Estabilizar operações v1. Implementar ou verificar a regra e registrar testes BR-ROUTES-OK e BR-ROUTES-EX em T0. Fase 2A + 2B; decisões D13, D01.
- [ ] 4.2 [BR-PAGE] Paginar com ordenação total. Implementar ou verificar a regra e registrar testes BR-PAGE-OK e BR-PAGE-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.3 [BR-IDEM] Definir identidade de comando. Implementar ou verificar a regra e registrar testes BR-IDEM-OK e BR-IDEM-EX em T0. Fase 2A + 2B; decisões D06, D13.
- [ ] 4.4 [BR-ERROR] Padronizar erros HTTP. Implementar ou verificar a regra e registrar testes BR-ERROR-OK e BR-ERROR-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.5 [BR-ASYNC] Expor operações longas. Implementar ou verificar a regra e registrar testes BR-ASYNC-OK e BR-ASYNC-EX em T0. Fase 2A + 2B; decisões D01, D08.
- [ ] 4.6 [BR-AUTH] Validar identidade antes do gateway. Implementar ou verificar a regra e registrar testes BR-AUTH-OK e BR-AUTH-EX em T2. Fase 2A + 2B; decisões D03, D02.
- [ ] 4.7 [BR-UOW] Controlar unidade transacional. Implementar ou verificar a regra e registrar testes BR-UOW-OK e BR-UOW-EX em T2. Fase 2A + 2B; decisões D02, D06.
- [ ] 4.8 [BR-MOCK] Isolar cenários de frontend. Implementar ou verificar a regra e registrar testes BR-MOCK-OK e BR-MOCK-EX em T2. Fase 2A + 2B; decisões D01, D13.
- [ ] 4.9 [BR-PARITY] Preservar semântica de resposta. Implementar ou verificar a regra e registrar testes BR-PARITY-OK e BR-PARITY-EX em T2. Fase 2A + 2B; decisões D13, D02.
- [ ] 4.10 [BR-MODULE] Separar transporte e persistência. Implementar ou verificar a regra e registrar testes BR-MODULE-OK e BR-MODULE-EX em T2. Fase 2A + 2B; decisões D02, D13.
- [ ] 4.11 [BR-PYSDK] Gerar cliente Python tipado. Implementar ou verificar a regra e registrar testes BR-PYSDK-OK e BR-PYSDK-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.12 [BR-TSSDK] Gerar cliente TypeScript. Implementar ou verificar a regra e registrar testes BR-TSSDK-OK e BR-TSSDK-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.13 [BR-DARTSDK] Gerar cliente Dart. Implementar ou verificar a regra e registrar testes BR-DARTSDK-OK e BR-DARTSDK-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.14 [BR-GEN] Reproduzir geração dos três SDKs. Implementar ou verificar a regra e registrar testes BR-GEN-OK e BR-GEN-EX em T0. Fase 2A + 2B; decisões D13.
- [ ] 4.15 [BR-STREAM] Retomar stream HTTP. Implementar ou verificar a regra e registrar testes BR-STREAM-OK e BR-STREAM-EX em T2. Fase 2A + 2B; decisões D07, D13.
- [ ] 4.16 [BR-LIMIT] Limitar taxa por escopo. Implementar ou verificar a regra e registrar testes BR-LIMIT-OK e BR-LIMIT-EX em T2. Fase 2A + 2B; decisões D13, D03.

- [ ] 4.17 [BR-KEYRACE] Serializar repetição de comando. Provar BR-KEYRACE-OK e BR-KEYRACE-EX em T2. Fase 2A + 2B; decisões D06.

- [ ] 4.18 [BR-KEYTTL] Reger identidade após retenção. Provar BR-KEYTTL-OK e BR-KEYTTL-EX em T2. Fase 2A + 2B; decisões D06, D16.

- [ ] 4.19 [BR-LOSTCOMMIT] Resolver confirmação incerta. Provar BR-LOSTCOMMIT-OK e BR-LOSTCOMMIT-EX em T2. Fase 2A + 2B; decisões D06, D02.

- [ ] 4.20 [BR-COMPONENTS] Compor contratos reutilizáveis. Provar BR-COMPONENTS-OK e BR-COMPONENTS-EX em T0. Fase 2A + 2B; decisões D13.

- [ ] 4.21 [BR-APISTAGE] Separar aceite contratual e integrado. Provar BR-APISTAGE-OK e BR-APISTAGE-EX em T0. Fase 2A + 2B; decisões D01.

- [ ] 4.22 [BR-SSECONTRACT] Versionar protocolo SSE. Provar BR-SSECONTRACT-OK e BR-SSECONTRACT-EX em T0. Fase 2A + 2B; decisões D07, D13.

- [ ] 4.23 [BR-EXISTENCE] Distinguir estados observáveis de existência. Provar BR-EXISTENCE-OK e BR-EXISTENCE-EX em T0. Fase 2A + 2B; decisões D02, D09, D13.

- [ ] 4.24 [BR-EXISTSCOPE] Restringir observação ao escopo autorizado. Provar BR-EXISTSCOPE-OK e BR-EXISTSCOPE-EX em T2. Fase 2A + 2B; decisões D02, D03, D13.

- [ ] 4.25 [BR-EXISTLIFE] Preservar ciclo e relações nas consultas. Provar BR-EXISTLIFE-OK e BR-EXISTLIFE-EX em T2. Fase 2A + 2B; decisões D03, D04, D05, D13.

- [ ] 4.26 [BR-FIXTURECAT] Catalogar fixtures determinísticas e cenários. Provar BR-FIXTURECAT-OK e BR-FIXTURECAT-EX em T0. Fase 2A + 2B; decisões D01, D03, D13, D15.

- [ ] 4.27 [BR-PYDVALID] Validar contratos com Pydantic v2. Provar BR-PYDVALID-OK e BR-PYDVALID-EX em T0. Fase 2A + 2B; decisões D02, D13.

- [ ] 4.28 [BR-SDKDRIFT] Automatizar geração e detectar divergências. Provar BR-SDKDRIFT-OK e BR-SDKDRIFT-EX em T0. Fase 2A + 2B; decisões D01, D02, D13.

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-fastapi-contracts --strict --no-interactive`.
