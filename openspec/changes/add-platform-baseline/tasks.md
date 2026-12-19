# Wave 0 • Coordenação

Pré-requisitos de integração — -. Ver [protocolo de execução](../../README.md).

## 1. GOV-01 Autoridade documental

- [ ] 1.1 Criar catálogo e ADRs de instância única, ownership SQL/HTTP, extensões e Federação futura.
- [ ] 1.2 Gerar sumários e testar links e estados inconsistentes com fixtures.
- [ ] 1.3 Comprovar os dois cenários GOV-01 e anexar evidência de que encontra o mesmo plano e distingue RC local, base e experimentos Prop4You.

## 2. GOV-02 Baseline reproduzível

- [ ] 2.1 Criar inventário sanitizado da RC e classificar os 30 DDL originais por pacote e maturidade.
- [ ] 2.2 Testar geração com e sem runner e comparar duas execuções para o mesmo SHA.
- [ ] 2.3 Comprovar os dois cenários GOV-02 e anexar evidência de que o inventário separa binários, extensões criadas, preload e funções exercitadas.

## 3. GOV-03 Orientação para agentes

- [ ] 3.1 Criar templates de ADR, migration, função, policy, evento, contrato e prova com dados sintéticos.
- [ ] 3.2 Publicar guias de design/review SQL, PGMQ, FastAPI e PGlite e testar o onboarding em clone limpo.
- [ ] 3.3 Comprovar os dois cenários GOV-03 e anexar evidência de que encontra exemplo, checklist, teste e regra de migration incremental.

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate add-platform-baseline --strict --no-interactive`.
