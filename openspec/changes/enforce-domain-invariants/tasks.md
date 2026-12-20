# Wave 1 • Banco de dados

Pré-requisitos de integração — add-platform-baseline. Ver [protocolo de execução](../../README.md).

## 1. DOM-A Identidade e autoria

- [x] 1.1 Especificar compatibilidade de IDs legados, exclusão lógica, restauração e política de ator ausente.
- [ ] 1.2 Adicionar migrations e testar UUID de outra versão, concorrência otimista, restauração e prefixos.
- [ ] 1.3 Comprovar os dois cenários DOM-A e anexar evidência de que criador permanece A, último ator é B e a versão avança uma vez.

## 2. DOM-B Contexto e isolamento

- [ ] 2.1 Classificar tabelas globais e por tenant, definir papéis, grants, RLS e fachada com acesso mínimo.
- [ ] 2.2 Testar leituras, comandos, views e status operacional com papéis reais e contextos alternados.
- [ ] 2.3 Comprovar os dois cenários DOM-B e anexar evidência de que cada consulta e auditoria observa somente seu contexto.

## 3. DOM-C Qualidade de dados

- [ ] 3.1 Versionar validação estrutural e normalização com compatibilidade para callers atuais.
- [ ] 3.2 Testar limites, hash e versão dos envelopes, gates e exemplos de país, preservando entradas brutas conforme retenção.
- [ ] 3.3 Comprovar os dois cenários DOM-C e anexar evidência de que a versão e o resultado esperado para cada país são reproduzíveis.

## 4. DOM-D Projeções e trilha

- [ ] 4.1 Revisar providers, SourceHub, Matrix, LeadFinder e LFG, manter módulos skeleton fora do aceite funcional.
- [ ] 4.2 Validar reprocessamento, gates, SystemArea, SRID e planos de leitura, retenção e minimização do audit.log.
- [ ] 4.3 Comprovar os dois cenários DOM-D e anexar evidência de que o grupo operacional mantém identidade e origem sem duplicação.

## 5. Wave 0.1 • provas por regra

- [ ] 5.1 [BR-UUID] Validar referências públicas. Implementar ou verificar a regra e registrar testes BR-UUID-OK e BR-UUID-EX em T2. Fase 1; decisões D05.
- [ ] 5.2 [BR-ACTOR] Distinguir criação de edição. Implementar ou verificar a regra e registrar testes BR-ACTOR-OK e BR-ACTOR-EX em T2. Fase 1; decisões D02, D03.
- [ ] 5.3 [BR-VERSION] Aplicar controle otimista. Implementar ou verificar a regra e registrar testes BR-VERSION-OK e BR-VERSION-EX em T2. Fase 1; decisões D02, D04.
- [ ] 5.4 [BR-SD01] Inicializar exclusão lógica. Implementar ou verificar a regra e registrar testes BR-SD01-OK e BR-SD01-EX em T2. Fase 1; decisões D04.
- [ ] 5.5 [BR-SD02] Registrar o instante da exclusão. Implementar ou verificar a regra e registrar testes BR-SD02-OK e BR-SD02-EX em T2. Fase 1; decisões D04.
- [ ] 5.6 [BR-SD03] Atribuir exclusão ao ator. Implementar ou verificar a regra e registrar testes BR-SD03-OK e BR-SD03-EX em T2. Fase 1; decisões D04, D03.
- [ ] 5.7 [BR-SD04] Desativar registro excluído. Implementar ou verificar a regra e registrar testes BR-SD04-OK e BR-SD04-EX em T2. Fase 1; decisões D04.
- [ ] 5.8 [BR-SD05] Omitir removidos das leituras usuais. Implementar ou verificar a regra e registrar testes BR-SD05-OK e BR-SD05-EX em T2. Fase 1; decisões D04, D03.
- [ ] 5.9 [BR-SD06] Repetir exclusão com idempotência. Implementar ou verificar a regra e registrar testes BR-SD06-OK e BR-SD06-EX em T2. Fase 1; decisões D06.
- [ ] 5.10 [BR-SD07] Respeitar unicidade ao restaurar. Implementar ou verificar a regra e registrar testes BR-SD07-OK e BR-SD07-EX em T2. Fase 1; decisões D05, D04.
- [ ] 5.11 [BR-SD08] Auditar restauração. Implementar ou verificar a regra e registrar testes BR-SD08-OK e BR-SD08-EX em T2. Fase 1; decisões D04.
- [ ] 5.12 [BR-SD09] Isolar exclusão e restauração. Implementar ou verificar a regra e registrar testes BR-SD09-OK e BR-SD09-EX em T2. Fase 1; decisões D03.
- [ ] 5.13 [BR-SD10] Resolver exclusões concorrentes. Implementar ou verificar a regra e registrar testes BR-SD10-OK e BR-SD10-EX em T2. Fase 1; decisões D04, D06.
- [ ] 5.14 [BR-SD11] Declarar política de dependentes. Implementar ou verificar a regra e registrar testes BR-SD11-OK e BR-SD11-EX em T2. Fase 1; decisões D04, D05.
- [ ] 5.15 [BR-SD12] Separar expurgo de exclusão. Implementar ou verificar a regra e registrar testes BR-SD12-OK e BR-SD12-EX em T2. Fase 1; decisões D16.
- [ ] 5.16 [BR-CTX] Limitar contexto à transação. Implementar ou verificar a regra e registrar testes BR-CTX-OK e BR-CTX-EX em T2. Fase 1; decisões D02, D03.
- [ ] 5.17 [BR-RLS] Aplicar políticas por papel. Implementar ou verificar a regra e registrar testes BR-RLS-OK e BR-RLS-EX em T2. Fase 1; decisões D03, D12.
- [ ] 5.18 [BR-SCHEMA] Delimitar ownership de schema. Implementar ou verificar a regra e registrar testes BR-SCHEMA-OK e BR-SCHEMA-EX em T2. Fase 1; decisões D02, D03.
- [ ] 5.19 [BR-JSON] Verificar limites e forma. Implementar ou verificar a regra e registrar testes BR-JSON-OK e BR-JSON-EX em T2. Fase 1; decisões D11.
- [ ] 5.20 [BR-GATES] Verificar os sete critérios de promoção. Implementar ou verificar a regra e registrar testes BR-GATES-OK e BR-GATES-EX em T2. Fase 1; decisões D18.
- [ ] 5.21 [BR-PHONE] Normalizar telefone por região. Implementar ou verificar a regra e registrar testes BR-PHONE-OK e BR-PHONE-EX em T2. Fase 1; decisões D18.
- [ ] 5.22 [BR-SCHEMAVER] Fixar schema de payload. Implementar ou verificar a regra e registrar testes BR-SCHEMAVER-OK e BR-SCHEMAVER-EX em T2. Fase 1; decisões D11, D18.
- [ ] 5.23 [BR-LINEAGE] Preservar proveniência. Implementar ou verificar a regra e registrar testes BR-LINEAGE-OK e BR-LINEAGE-EX em T2. Fase 1; decisões D18, D06.
- [ ] 5.24 [BR-MATRIX] Separar mapeamento e promoção. Implementar ou verificar a regra e registrar testes BR-MATRIX-OK e BR-MATRIX-EX em T2. Fase 1; decisões D18, D02.
- [ ] 5.25 [BR-LFG] Retomar materialização por item. Implementar ou verificar a regra e registrar testes BR-LFG-OK e BR-LFG-EX em T2. Fase 1; decisões D18.
- [ ] 5.26 [BR-GEO] Validar projeção SystemArea. Implementar ou verificar a regra e registrar testes BR-GEO-OK e BR-GEO-EX em T2. Fase 1; decisões D18.
- [ ] 5.27 [BR-VIEW] Controlar atualização de projeções. Implementar ou verificar a regra e registrar testes BR-VIEW-OK e BR-VIEW-EX em T2. Fase 1; decisões D12, D03.
- [ ] 5.28 [BR-AUDIT] Minimizar auditoria. Implementar ou verificar a regra e registrar testes BR-AUDIT-OK e BR-AUDIT-EX em T2. Fase 1; decisões D02, D16.
- [ ] 5.29 [BR-INDEX] Justificar índices por consulta. Implementar ou verificar a regra e registrar testes BR-INDEX-OK e BR-INDEX-EX em T2. Fase 1; decisões D15, D12.
- [ ] 5.30 [BR-PART] Reter partições com segurança. Implementar ou verificar a regra e registrar testes BR-PART-OK e BR-PART-EX em T2. Fase 1; decisões D16, D07.
- [ ] 5.31 [BR-TRIGGER] Restringir efeitos transacionais. Implementar ou verificar a regra e registrar testes BR-TRIGGER-OK e BR-TRIGGER-EX em T2. Fase 1; decisões D02, D08.
- [ ] 5.32 [BR-EMAIL] Distinguir normalização de identidade. Implementar ou verificar a regra e registrar testes BR-EMAIL-OK e BR-EMAIL-EX em T2. Fase 1; decisões D05, D18.
- [ ] 5.33 [BR-RPC] Fixar contrato de funções e procedures. Implementar ou verificar a regra e registrar testes BR-RPC-OK e BR-RPC-EX em T2. Fase 1; decisões D02, D13.
- [ ] 5.34 [BR-RETENTION] Aplicar retenção por finalidade. Implementar ou verificar a regra e registrar testes BR-RETENTION-OK e BR-RETENTION-EX em T2. Fase 1; decisões D16.

- [ ] 5.35 [BR-TENANCY] Classificar propriedade de dados. Provar BR-TENANCY-OK e BR-TENANCY-EX em T2. Fase 1; decisões D03.

- [ ] 5.36 [BR-PRINCIPAL] Distinguir principais. Provar BR-PRINCIPAL-OK e BR-PRINCIPAL-EX em T2. Fase 1; decisões D03, D02.

- [ ] 5.37 [BR-ACCESS] Definir matriz de permissão. Provar BR-ACCESS-OK e BR-ACCESS-EX em T2. Fase 1; decisões D03.

- [ ] 5.38 [BR-DEACTIVATE] Desativar sem excluir. Provar BR-DEACTIVATE-OK e BR-DEACTIVATE-EX em T2. Fase 1; decisões D04.

- [ ] 5.39 [BR-PRESTATE] Preservar estado histórico. Provar BR-PRESTATE-OK e BR-PRESTATE-EX em T2. Fase 1; decisões D04.

- [ ] 5.40 [BR-NATKEY] Classificar unicidade por entidade. Provar BR-NATKEY-OK e BR-NATKEY-EX em T2. Fase 1; decisões D05.

- [ ] 5.41 [BR-DEPEND] Formalizar dependências de lifecycle. Provar BR-DEPEND-OK e BR-DEPEND-EX em T2. Fase 1; decisões D04, D05.

- [ ] 5.42 [BR-PAYCLASS] Separar categorias de JSON. Provar BR-PAYCLASS-OK e BR-PAYCLASS-EX em T2. Fase 1; decisões D11.

- [ ] 5.43 [BR-GATEPOL] Validar as chaves de promoção. Provar BR-GATEPOL-OK e BR-GATEPOL-EX em T2. Fase 1; decisões D18.

- [ ] 5.44 [BR-GATEEVAL] Separar candidato de promoção. Provar BR-GATEEVAL-OK e BR-GATEEVAL-EX em T2. Fase 1; decisões D18.

- [ ] 5.45 [BR-FEEDBACK] Contabilizar feedback elegível. Provar BR-FEEDBACK-OK e BR-FEEDBACK-EX em T2. Fase 1; decisões D18, D03.

- [ ] 5.46 [BR-DISPUTE] Tratar disputa e revogação. Provar BR-DISPUTE-OK e BR-DISPUTE-EX em T2. Fase 1; decisões D18.

- [ ] 5.47 [BR-EXTRACT] Limitar extração por provider. Provar BR-EXTRACT-OK e BR-EXTRACT-EX em T2. Fase 1; decisões D18, D11.

- [ ] 5.48 [BR-PROJREAD] Controlar leitura da projeção. Provar BR-PROJREAD-OK e BR-PROJREAD-EX em T2. Fase 1; decisões D12, D03.

- [ ] 5.49 [BR-RETENTIONCLASS] Catalogar retenção por finalidade. Provar BR-RETENTIONCLASS-OK e BR-RETENTIONCLASS-EX em T2. Fase 1; decisões D16.

- [ ] 5.50 [BR-GATECORPUS] Comprovar corpus representativo. Provar BR-GATECORPUS-OK e BR-GATECORPUS-EX em T2. Fase 1; decisões D18.

- [ ] 5.51 [BR-GATESEM] Comprovar aprovação semântica. Provar BR-GATESEM-OK e BR-GATESEM-EX em T2. Fase 1; decisões D18.

- [ ] 5.52 [BR-GATESTABLE] Comprovar estabilidade ou particularidade. Provar BR-GATESTABLE-OK e BR-GATESTABLE-EX em T2. Fase 1; decisões D18.

- [ ] 5.53 [BR-GATEREL] Demonstrar necessidade relacional. Provar BR-GATEREL-OK e BR-GATEREL-EX em T2. Fase 1; decisões D18.

- [ ] 5.54 [BR-GATECAST] Comprovar conversão segura. Provar BR-GATECAST-OK e BR-GATECAST-EX em T2. Fase 1; decisões D18.

- [ ] 5.55 [BR-GATELINE] Comprovar linhagem durável. Provar BR-GATELINE-OK e BR-GATELINE-EX em T2. Fase 1; decisões D18.

- [ ] 5.56 [BR-GATEPII] Classificar privacidade. Provar BR-GATEPII-OK e BR-GATEPII-EX em T2. Fase 1; decisões D18, D16.

## 6. Encerramento

- [ ] 6.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate enforce-domain-invariants --strict --no-interactive`.
