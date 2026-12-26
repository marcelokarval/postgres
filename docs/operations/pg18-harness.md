# Preflight dos harnesses PG18

O job `pg18-sources` executa ShellCheck nos scripts reais produzidos pelas avaliações Nix de `checks.x86_64-linux.psql_18` e `psql_18_slim`, antes da auditoria de fontes e dos builds. A falha bloqueia os jobs dependentes. Execute no Linux x86_64 com Nix 2.34.6, flakes, Python 3 e ShellCheck disponíveis:

```bash
python3 scripts/test-pg18-harness.py
python3 scripts/check-pg18-harness.py
```

O verificador inspeciona o esquema versão 4 de `nix derivation show`, identifica exatamente uma derivação imediata `postgres-18*-check-harness` por check e analisa seu `env.text` com ShellCheck em modo Bash. Não executa o texto nem compila PostgreSQL. Ausência de ferramenta, erro de avaliação, esquema inesperado, múltiplos candidatos, script vazio ou qualquer diagnóstico ShellCheck falham o preflight. A avaliação Nix ainda pode exigir rede e realizar trabalho necessário à avaliação. Os testes usam fixtures e incluem um aviso que deve falhar; o diagnóstico exibido nesse teste é esperado. O preflight não substitui builds, testes funcionais ou evidência de runtime.

Na execução Actions [51058125460](https://github.com/marcelokarval/postgres/actions/runs/51058125460), os jobs full `157648391997` e slim `157648391956` registraram salvamento dos respectivos caches; o job checks-packages `157751220452` restaurou o cache full, cerca de 2093 MB. Isso não demonstra reuso entre PRs nem restauração do slim. Confira o SHA, chave, escopo e logs da execução efetiva; cache é best effort e não constitui resultado de teste. Consulte [reuso Nix](nix-reuse.md).
