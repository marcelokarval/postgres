# Wave 1 • Banco de dados

Pré-requisitos de integração — add-platform-baseline. Ver [protocolo de execução](../../README.md).

## 1. DOM-A Identidade e autoria

- [ ] 1.1 Especificar compatibilidade de IDs legados, exclusão lógica, restauração e política de ator ausente.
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

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate enforce-domain-invariants --strict --no-interactive`.
