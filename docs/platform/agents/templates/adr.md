# ADR NNNN — título

Estado: proposed | Responsável: preencher | Data: preencher

## Contexto e problema
Preencher fatos, restrições e alternativas.

## Decisão e consequências
Preencher decisão, trade-offs, compatibilidade e operação. Topologia futura exige métrica e aprovação específica; não presumir aceite.

## Evidência e revisão
Referenciar mudança, cenários, SHA e parecer independente. Aprovação ausente mantém proposta aberta.

## Exemplo sintético: identificador de pedido

**Estado:** proposed. **Contexto:** dois consumidores de teste precisam referenciar o mesmo pedido sem conhecer sua chave interna. **Decisão proposta:** expor um identificador público validado pela fachada SQL; manter a chave interna privada. **Consequência:** consumidores dependem da função de resolução e a migração requer testes de compatibilidade. **Evidência:** ainda não executada; cenários positivo e identificador inexistente aguardam revisão independente.
