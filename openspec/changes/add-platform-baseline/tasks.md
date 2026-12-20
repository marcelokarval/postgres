# Wave 0 • Coordenação

Pré-requisitos de integração — -. Ver [protocolo de execução](../../README.md).

## 1. GOV-01 Autoridade documental

- [x] 1.1 Criar catálogo e ADRs de instância única, ownership SQL/HTTP, extensões e Federação futura.
- [x] 1.2 Gerar sumários e testar links e estados inconsistentes com fixtures.
- [x] 1.3 Comprovar os dois cenários GOV-01 e anexar evidência de que encontra o mesmo plano e distingue RC local, base e experimentos Prop4You.

## 2. GOV-02 Baseline reproduzível

- [x] 2.1 Criar inventário sanitizado da RC e classificar os 30 DDL originais por pacote e maturidade.
- [x] 2.2 Testar geração com e sem runner e comparar duas execuções para o mesmo SHA.
- [x] 2.3 Comprovar os dois cenários GOV-02 e anexar evidência de que o inventário separa binários, extensões criadas, preload e funções exercitadas.

## 3. GOV-03 Orientação para agentes

- [x] 3.1 Criar templates de ADR, migration, função, policy, evento, contrato e prova com dados sintéticos.
- [x] 3.2 Publicar guias de design/review SQL, PGMQ, FastAPI e PGlite e testar o onboarding em clone limpo.
- [x] 3.3 Comprovar os dois cenários GOV-03 e anexar evidência de que encontra exemplo, checklist, teste e regra de migration incremental.

## 4. Wave 0.1 • provas por regra

- [x] 4.1 [BR-MAP] Manter catálogo canônico. Implementar ou verificar a regra e registrar testes BR-MAP-OK e BR-MAP-EX em T0. Fase 0; decisões D17.
- [x] 4.2 [BR-ADR] Fixar fronteiras arquiteturais. Implementar ou verificar a regra e registrar testes BR-ADR-OK e BR-ADR-EX em T0. Fase 0; decisões D02, D17.
- [x] 4.3 [BR-BASELINE] Distinguir evidência histórica. Implementar ou verificar a regra e registrar testes BR-BASELINE-OK e BR-BASELINE-EX em T0. Fase 0; decisões D17.
- [x] 4.4 [BR-TRACE] Manter cobertura verificável. Implementar ou verificar a regra e registrar testes BR-TRACE-OK e BR-TRACE-EX em T0. Fase 0; decisões D17.
- [x] 4.5 [BR-READY] Definir prontidão de tarefa. Implementar ou verificar a regra e registrar testes BR-READY-OK e BR-READY-EX em T0. Fase 0; decisões D17.
- [x] 4.6 [BR-GUIDE] Publicar instruções portáveis. Implementar ou verificar a regra e registrar testes BR-GUIDE-OK e BR-GUIDE-EX em T0. Fase 0; decisões D17.
- [x] 4.7 [BR-DONE] Exigir evidência independente. Implementar ou verificar a regra e registrar testes BR-DONE-OK e BR-DONE-EX em T0. Fase 0; decisões D17.
- [x] 4.8 [BR-NAMING] Validar nomes de artefatos. Implementar ou verificar a regra e registrar testes BR-NAMING-OK e BR-NAMING-EX em T0. Fase 0; decisões D10, D17.
- [x] 4.9 [BR-REVIEW] Separar autoria e revisão. Implementar ou verificar a regra e registrar testes BR-REVIEW-OK e BR-REVIEW-EX em T0. Fase 0; decisões D17.

- [x] 4.10 [BR-SEMANTIC] Versionar revisão de regra. Provar BR-SEMANTIC-OK e BR-SEMANTIC-EX em T0. Fase 0; decisões D17.

- [x] 4.11 [BR-SCOPECHANGE] Revisar alteração de escopo. Provar BR-SCOPECHANGE-OK e BR-SCOPECHANGE-EX em T0. Fase 0; decisões D17.

- [x] 4.12 [BR-EVIDENCE] Separar estados de evidência. Provar BR-EVIDENCE-OK e BR-EVIDENCE-EX em T0. Fase 0; decisões D17.

- [x] 4.13 [BR-DOCSYNC] Sincronizar as entradas a cada alteração. Provar BR-DOCSYNC-OK e BR-DOCSYNC-EX em T0. Fase 0; decisões D17.

- [x] 4.14 [BR-AGENTROLE] Distribuir autoria e revisão. Provar BR-AGENTROLE-OK e BR-AGENTROLE-EX em T0. Fase 0; decisões D17.

- [x] 4.15 [BR-AGENTPROOF] Revalidar os dois pareceres. Provar BR-AGENTPROOF-OK e BR-AGENTPROOF-EX em T0. Fase 0; decisões D17.

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-platform-baseline --strict --no-interactive`.
