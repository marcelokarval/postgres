# Conferência de resultados PG18

<!-- impact: infra -->

O verificador T0 recalcula o diff Git entre base e HEAD, sem renomeações, e usa o mapa de `scripts/pg18-ci-impact.py` para exigir cada check selecionado. Caminhos não classificados, diff vazio e ausência de qualquer resultado obrigatório bloqueiam. O alvo deve ser o HEAD do checkout, e ambos os SHAs devem ser completos e a base deve ser ancestral do alvo. A base deve corresponder à base real do evento; selecioná-la incorretamente pode omitir mudanças. Informe um único perfil por execução.

Prepare um JSON com os resultados declarados para o mesmo SHA e perfil. Os nomes precisam coincidir exatamente com os selecionados pelo mapa; alguns descrevem provas que ainda não possuem job CI. Exemplo para alteração somente documental (substitua o SHA):

```json
{"results": [
  {"check": "ci.yml:check-release-version", "sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "profile": "full", "status": "PASS"},
  {"check": "openspec-coverage.yml:traceability", "sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "profile": "full", "status": "PASS"}
]}
```

```bash
python3 scripts/pg18-check-results.py --base "$BASE_SHA" --sha "$HEAD_SHA" --profile full --results results.json
python3 scripts/test-pg18-check-results.py
```

A saída identifica cada etapa e perfil. `MISSING`, `WRONG_SHA`, `WRONG_PROFILE`, `FAIL`, `SKIPPED`, `BLOCKED`, `CANCELLED` e `TIMEOUT` bloqueiam; checks duplicados, não selecionados ou campos inválidos também são recusados. Retorno 0 indica que as declarações fornecidas cobrem os checks selecionados; 1 indica bloqueio no relatório e 2 entrada ou execução inválida.

O JSON é uma declaração, não uma coleta autenticada dos resultados de Actions ou de provas manuais. Confira a procedência, execução, logs sanitizados e ambiente das evidências antes de qualquer promoção. Este comando não está ligado a um job de promoção e não comprova T2, execução em KVM nem critérios adicionais de release. O mapa e filtros dos workflows podem divergir; consulte [impacto](pg18-impact.md).
