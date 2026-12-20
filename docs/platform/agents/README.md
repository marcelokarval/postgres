# Orientação portátil para agentes

<!-- impact: governance -->

Comece em [AGENTS.md](../../../AGENTS.md), siga a ordem de leitura e o [protocolo](../../../openspec/README.md). A baseline e estes guias são propostas: não promovem provas históricas nem substituem aceite. Execute `python3 scripts/check-progress.py` e registre falhas; uma história Git incompleta pode impedir a verificação. Identifique tarefa, dependências, responsável, critérios, cenários, nível de prova e arquivos antes de editar. Coordene com os demais agentes, inclusive reservas fora deste mecanismo local.

Reserve caminhos antes de escrever, em um registro compartilhado por todos os participantes, inclusive entre worktrees. Exemplo (execute na raiz; Python 3 em sistema com `flock`):

```bash
python3 scripts/onboarding-reservations.py --registry /tmp/pg18-reservas.json reserve --owner agente-a docs/exemplo.md
python3 scripts/onboarding-reservations.py --registry /tmp/pg18-reservas.json list
python3 scripts/onboarding-reservations.py --registry /tmp/pg18-reservas.json release --owner agente-a docs/exemplo.md
```

O registro é consultivo: todos devem usar o mesmo caminho absoluto em filesystem compartilhado que suporte locks. Não detecta edições feitas fora dele nem coordena máquinas sem armazenamento comum. Colisão de arquivo ou diretório exige aguardar ou divisão explícita de escopo antes da edição. Não libere reserva de outro owner; coordene retomada de reservas abandonadas. Não exponha segredos no registro.

Para iniciar uma função SQL: leia [design e revisão](design-review.md), copie os [templates](templates/README.md), reserve migration e arquivos afetados, crie migration incremental e teste cenários positivos e negativos. Execute `python3 scripts/test-onboarding.py` para verificar o material num clone local limpo; requer Git e Python 3, e cria somente arquivos temporários. A verificação usa HEAD mais o diff staged para incluir esta entrega antes do commit; conflitos com HEAD bloqueiam o teste. Ela não executa PostgreSQL nem substitui T1/T2 ou revisão independente.

- [Design e revisão SQL, migrations e performance](design-review.md)
- [Filas PGMQ e eventos](pgmq.md)
- [Contratos FastAPI](fastapi.md)
- [Laboratório PGlite](pglite.md)
- [Templates e exemplos sintéticos](templates/README.md)

Registre evidência por cenário, SHA, ambiente, comando, resultado esperado e observado; distinga T0, T1 e T2. Ausência de runtime é BLOCKED, não PASS. Autor não aprova o próprio trabalho; revisão técnica e semântica independentes devem apontar para o mesmo SHA. Os modelos previstos pela wave indisponíveis mantêm revisão pendente.
