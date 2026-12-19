# Wave 1 • Ferramentas SQL

Pré-requisitos de integração — add-platform-baseline. Ver [protocolo de execução](../../README.md).

## 1. DDL-A Plano determinístico

- [ ] 1.1 Definir manifesto com package_id, versão, depends_on, arquivos, capacidade e modo transacional, incluindo bootstrap base.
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

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate make-ddl-installs-atomic --strict --no-interactive`.
