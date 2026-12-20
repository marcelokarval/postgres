# Wave 1 • Ferramentas SQL

Pré-requisitos de integração — add-platform-baseline. Ver [protocolo de execução](../../README.md).

## 1. DDL-A Plano determinístico

- [x] 1.1 Definir manifesto com package_id, versão, depends_on, arquivos, capacidade e modo transacional, incluindo bootstrap base.
- [ ] 1.2 Testar ciclos, dependência ausente, checksum alterado, histórico legado e --schema.
- [ ] 1.3 Comprovar os dois cenários DDL-A e anexar evidência de que dry-run lista arquivos qualificados em ordem estável sem abrir conexão.

## 2. DDL-B Commit consistente

- [ ] 2.1 Implementar serialização, transação e ledger separado de tentativas, sem suprimir erro de leitura.
- [ ] 2.2 Injetar falha de teste antes do commit, testar reapply e concorrência em PG18 descartável.
- [ ] 2.3 Comprovar os dois cenários DDL-B e anexar evidência de que há um efeito e uma linha aplicada por arquivo.

## 3. DDL-C Laboratórios descartáveis

- [ ] 3.1 Trocar contagem fixa por manifesto e exigir identificação positiva do alvo e opção de reset.
- [ ] 3.2 Cobrir recusa de alvo indevido com doubles e validar criação e limpeza somente no laboratório isolado.
- [ ] 3.3 Comprovar os dois cenários DDL-C e anexar evidência de que cada um usa base e diretório próprios e compara migrations ao manifesto.

## 4. Wave 0.1 • provas por regra

- [ ] 4.1 [BR-PLAN] Resolver o grafo de pacotes. Implementar ou verificar a regra e registrar testes BR-PLAN-OK e BR-PLAN-EX em T0. Fase 1; decisões D10.
- [ ] 4.2 [BR-DRIFT] Preservar migrations instaladas. Implementar ou verificar a regra e registrar testes BR-DRIFT-OK e BR-DRIFT-EX em T0. Fase 1; decisões D10.
- [ ] 4.3 [BR-LOCK] Serializar instaladores concorrentes. Implementar ou verificar a regra e registrar testes BR-LOCK-OK e BR-LOCK-EX em T2. Fase 1; decisões D10.
- [ ] 4.4 [BR-ATOM] Confirmar DDL e ledger juntos. Implementar ou verificar a regra e registrar testes BR-ATOM-OK e BR-ATOM-EX em T2. Fase 1; decisões D10.
- [ ] 4.5 [BR-RESUME] Isolar operações não transacionais. Implementar ou verificar a regra e registrar testes BR-RESUME-OK e BR-RESUME-EX em T2. Fase 1; decisões D10.
- [ ] 4.6 [BR-RESET] Exigir posse do laboratório. Implementar ou verificar a regra e registrar testes BR-RESET-OK e BR-RESET-EX em T2. Fase 1; decisões D14.
- [ ] 4.7 [BR-REAPPLY] Verificar manifesto integral. Implementar ou verificar a regra e registrar testes BR-REAPPLY-OK e BR-REAPPLY-EX em T2. Fase 1; decisões D10.

- [ ] 4.8 [BR-LEDGER] Versionar ledger e histórico de tentativas. Provar BR-LEDGER-OK e BR-LEDGER-EX em T0. Fase 1; decisões D10.

- [ ] 4.9 [BR-NONTRANS] Retomar operações não transacionais. Provar BR-NONTRANS-OK e BR-NONTRANS-EX em T2. Fase 1; decisões D10.

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate make-ddl-installs-atomic --strict --no-interactive`.
