<!-- impact: ddl -->
# Laboratórios DDL descartáveis

Cada execução exige um ID exclusivo de 16 caracteres hexadecimais minúsculos (`LAB_ID`) e um proprietário PostgreSQL dedicado. O endpoint aceito é `127.0.0.1:54318`. O reset e a limpeza só ocorrem com `--reset`. Não reutilize um ID entre worktrees ou tarefas. O relatório e os arquivos temporários da prova base usam diretórios por ID.

Antes da prova, um operador deve provisionar **em uma instância local isolada** dois bancos vazios, pertencentes ao usuário que executará a prova. Os nomes e comentários precisam corresponder exatamente ao tipo (`base` ou `prop4you`) e ID:

- Banco de controle: `pg18_guard_<tipo>_<id>`, comentário `ddl-lab:<tipo>:<id>:guard`.
- Banco descartável: `pg18_lab_<tipo>_<id>`, comentário `ddl-lab:<tipo>:<id>:target`.

Os marcadores são uma identificação operacional independente do nome, não uma prova criptográfica nem uma autorização para usar instâncias compartilhadas. O operador deve verificar o isolamento antes de provisioná-los. O usuário precisa de permissão para criar bancos. Nunca marque um banco contendo dados a preservar. A prova recusa banco ausente, marcador ausente ou divergente, proprietário divergente, endpoint inválido e conexões ativas; ela não encerra sessões. Uma falha entre a criação e a marcação pode deixar um banco sem marcador: investigue e remova-o manualmente somente após verificar sua identidade.

Exemplos, substituindo ID, proprietário e credencial pelos valores do laboratório já provisionado:

```bash
LAB_ID=0123456789abcdef PGUSER=lab_owner PGPASSWORD='...' scripts/proof-ddl-base-lab.sh --reset
LAB_ID=0123456789abcdef PGUSER=lab_owner PGPASSWORD='...' KEEP_DB=1 scripts/proof-prop4you-ddl-lab.sh --reset
```

A prova Prop4You remove o alvo ao final por padrão; `KEEP_DB=1` o preserva. A limpeza repete a verificação dos dois marcadores e proprietários. A próxima execução requer novamente um alvo marcado já provisionado. Uma falha da prova preserva o banco para investigação. A prova base preserva o alvo. Ambos os scripts resolvem e validam hashes e dependências do manifesto antes do reset; a prova base também compara nomes e checksums no ledger. A prova Prop4You aplica os arquivos diretamente na ordem do manifesto e ainda não comprova um ledger de migrations para esses arquivos.

Validação offline: `python3 scripts/test-ddl-lab-guard.py`. Esses testes usam doubles; não substituem a prova T2 em PostgreSQL isolado nem comprovam exclusividade contra alterações concorrentes de terceiros.

As provas `proof-prop4you-lfg-jsonschema-registry.sh`, `proof-prop4you-lfg-projection-candidate-board.sh` e `proof-prop4you-lfg-systemarea-autocomplete-geography.sh` recebem os mesmos `LAB_ID`, `PGUSER`, `PGPASSWORD` e `--reset`. Cada uma executa a prova Prop4You com preservação temporária, usa o banco marcado na etapa seguinte e passa a limpeza final pelo mesmo guard. `KEEP_DB=1` preserva o alvo também nessas provas; use IDs diferentes para provas simultâneas.
