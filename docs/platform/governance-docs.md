# Verificações documentais de governança

<!-- impact: governance -->

Na raiz, com Python 3 e Git:

```bash
python3 scripts/test-governance-docs.py
python3 scripts/test-platform-docs.py
python3 scripts/check-platform-docs.py
```

A suíte nomeia cenários T0 de BR-MAP, BR-ADR, BR-BASELINE, BR-TRACE, BR-READY, BR-GUIDE, BR-NAMING e BR-DOCSYNC. Usa cópias e dados sintéticos: links e provas ausentes; limites dos ADRs e proposta futura bloqueada; separação da RC histórica e digest divergente; matriz e revisão semântica; reserva e colisão de caminhos; guias e comandos inexistentes; prefixos duplicados, nomes inválidos e preservação de migrations aplicadas; sumários divergentes e impacto documental. A verificação da matriz opera sobre cópia sem registros de progresso; cobertura estrutural não representa aceite de execução.

Para provar também a sintaxe Mermaid com Node e as dependências `mermaid@11.12.2` e `jsdom@26.1.0` instaladas num diretório temporário:

```bash
python3 scripts/test-governance-mermaid.py --dependencies /caminho/para/dependencias
```

O teste executa o mesmo verificador da CI numa cópia, depois injeta diagrama inválido e exige falha. Se Node ou as dependências faltarem, a prova não passou. Revisão humana ainda deve conferir se o diagrama representa os caminhos normais e excepcionais.

`scripts/governance-docs.py` fornece funções reutilizáveis para verificação de propostas: `topology`, `migrations`, `readiness` e `guide_commands`. A validação de migrations recebe conteúdo proposto, reservas e ledger de hashes confiáveis do mesmo pacote; o chamador deve fornecer o conjunto completo e atualizado. A verificação de prontidão recebe estado, critérios, owner, prova, dependências concluídas e reservas; as reservas são consultivas e dependem de todos usarem o mesmo registro compartilhado. A verificação de comandos examina blocos bash/sh dos guias e caminhos locais `scripts/`, sem executar exemplos nem verificar disponibilidade de serviços. Evidências de topologia fornecidas à função indicam necessidade de revisão; não autorizam implantação.

Os checks são T0 e não substituem aplicação SQL, revisão de mérito, checagem de reservas fora do registro ou aprovação independente. Inventário atual sem runner permanece BLOCKED; nenhuma task é encerrada automaticamente. A prova de fluxo Mermaid não determina automaticamente a correção semântica do diagrama.
