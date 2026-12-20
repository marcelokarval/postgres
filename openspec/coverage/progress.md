# Wave 0.2 • Execução e evidências

[Wave 0.3](../../docs/wave-0-3.md) · O manifesto atual contém 254 tarefas. O total de 236 abaixo descreve a Wave 0.2.

Esta etapa implementa controles transversais das decisões D01, D14, D17 e D18. Não encerra nenhuma das 236 tarefas do plano. A revisão de 19/12/2026 é histórica. O estado corrente das tarefas vem dos arquivos tasks.md e de [progress.json](progress.json). O registro semantic-review.json descreve o conteúdo revisado antes da implementação. A nota normativa deve coincidir com a regra. Um hash detecta mudança, sem certificar a verdade de uma prova.

## Seleção de trabalho

Execute na raiz do clone com Python 3.11+, histórico Git disponível e PyYAML 6.0.3 para a verificação dos workflows.

```bash
python3 scripts/check-spec-coverage.py
python3 scripts/check-progress.py --json
python3 scripts/test-spec-coverage.py
python3 scripts/test-progress.py
python3 scripts/check-workflows.py
python3 scripts/test-workflows.py
OPENSPEC_TELEMETRY=0 npx --yes @fission-ai/openspec@2.4.1 validate --all --strict --no-interactive
```

O segundo comando emite o manifesto JSON com ready, tasks, IDs qualificados change/número, títulos, dependências, fases, cenários, níveis mínimos e fingerprint. A primeira tarefa é add-platform-baseline/1.1. O grafo exige 1.1 → 1.2 → 1.3 antes de 1-lab e 2A. As outras frentes da Wave 1 exigem encerramento completo da governança. GOV-02 e GOV-03 avançam em paralelo após GOV-01.

O manifesto 3.1 inclui em T0 a prova do marco e os pares OK/EX de BR-EXISTENCE, BR-EXISTSCOPE, BR-EXISTLIFE, BR-FIXTURECAT, BR-PYDVALID, BR-SDKDRIFT e BR-MOCK em ambiente simulado. BR-PARITY, BR-ASYNC e BR-GEN exigem integração real em 2B. A prova do marco 2A inclui 202 simulado, snapshot e smoke dos três clientes contra o mock. As tarefas 4.N continuam abertas até as provas T0 e T2 na 2B. O marco 2A termina em add-fastapi-contracts/3.1 após 1.1, 1.2 e 2.1 da mesma mudança. Wave 3 exige esse marco e a conclusão das três frentes da Wave 1. A integração 2B e as provas conjuntas T0/T2 da API exigem encerramento da Wave 3. A Wave 4 exige LAB-A 1.3, distribuição e instalador. A Wave 5 exige 2B, 3 e 4. Cada fechamento exige todas as tarefas da sua mudança. A ordem no manifesto determina elegibilidade. Para trabalhar em paralelo, reservar arquivos conforme AGENTS.md e evitar edições concorrentes no mesmo catálogo.

## Registro de evidências

O objeto em progress.json é indexado pelo ID qualificado. Ausência de registro produz TODO se há dependência aberta, READY quando todas foram encerradas. Os outros estados são declarativos. O verificador valida o estado atual e não reconstrói o histórico das transições. Para cada registro, copiar fingerprint do manifesto e indicar owner. BLOCKED requer reason. IN_PROGRESS requer dependências concluídas. IMPLEMENTED acrescenta commit completo existente na história do checkout. VERIFIED exige resultados por cenário e nível. REVIEWED e DONE também exigem reviewer diferente do owner, reviewed_commit igual ao commit de implementação e verdict APPROVED. Somente DONE corresponde a [x]. Se uma dependência for reaberta, revisar seus dependentes.

Exemplo de formato para a primeira tarefa. Os marcadores devem ser substituídos por valores reais. Commitar a implementação antes do relatório que a referencia.

```json
{
  "add-platform-baseline/1.1": {
    "state": "DONE",
    "owner": "<autor>",
    "fingerprint": "<manifesto>",
    "commit": "<SHA Git de 40 caracteres>",
    "reviewer": "<revisor independente>",
    "reviewed_commit": "<mesmo SHA>",
    "verdict": "APPROVED",
    "results": [{
      "case": "add-platform-baseline/1.1",
      "level": "T0",
      "command": "<comando reproduzível>",
      "environment": "<ambiente e versões>",
      "expected": "<critério>",
      "observed": "<resultado>",
      "status": "PASS",
      "artifact": "governance/catalogue.txt",
      "sha256": "<hash do artefato sanitizado>"
    }]
  }
}
```

Os artefatos ficam em openspec/evidence/. T2 exige também image com digest sha256 da imagem. Para BRs usar exatamente os pares case/level emitidos. Para requisitos gerais -OK e -EX correspondem a Aceite e Exceção. O relatório narrativo continua seguindo evidence-template.md, incluindo falhas e comandos de limpeza. Registrar provas incompletas como BLOCKED com motivo. Os campos declarados não autenticam pessoas nem reexecutam comandos. Revisar artefatos, origem, escopo de alteração posterior e identidade no PR. Não aceitar somente um arquivo com hash válido.

## CI do fork

O [inventário](workflows.json) cobre seis workflows com leitura do repositório. Ao alterar eventos ou runners, atualizar o inventário e executar os dois comandos de validação de workflows acima. Validar também com `actionlint .github/workflows/*.yml`.

| Workflow | Responsabilidade |
| --- | --- |
| ci.yml | Confere alvos PG18, inventário, referências de actions fixadas por SHA, permissões e dependências de jobs. |
| check-shellscripts.yml | Executa ShellCheck nos scripts administrativos e verifica erros nos scripts PG18. |
| openspec-coverage.yml | Valida rastreabilidade, progresso e OpenSpec estrito. |
| pg18-validation.yml | Em mudanças nos caminhos monitorados ou por disparo manual, roda Nix, extensões e Dockerfile-18 no Linux x64. |
| pg18-validation-self-hosted.yml | Só manual, em ref confiável no [runner local](../../docs/pg18-self-hosted-runner.md). |
| update-flake-lock.yml | Só manual. Baixar o artefato candidate-flake-lock, revisar o diff e propor o novo flake.lock em PR próprio. |

Foram retirados 21 workflows herdados. AMI, QEMU, testinfra, espelhamento, releases DockerHub, CLI, migrations e pg_upgrade dependiam da infraestrutura ou do processo de distribuição do upstream. As matrizes de banco, CLI, Docker e Nix antigas foram substituídas pela cobertura específica de PG18 x64. A atualização secundária do lock perdeu o agendamento. A validação atual não cobre publicação, PG15/17 ou ARM.

Antes do merge em develop, conferir regras de proteção que exijam nomes de jobs removidos. Execuções antigas permanecem no histórico. O cache público NixOS pode exigir compilação local de dependências antes disponíveis no S3. Confirmar os dois jobs PG18 no GitHub. Fila, timeout e validação estática não comprovam o runtime.

## Regras de promoção

BR-GATEEVAL segue a constraint do DDL 0006. blocked preserva o candidato pendente. not_applicable é permitido apenas para critérios opcionais. Os sete obrigatórios exigem passed e evaluation_result=pass. Nenhuma migration já aplicada foi alterada.
