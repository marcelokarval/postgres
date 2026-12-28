# Função e teste sintético

Exemplo isolado para banco descartável, sem representar domínio implantado:

```sql
CREATE SCHEMA exemplo;
CREATE FUNCTION exemplo.dobro(valor integer) RETURNS integer
LANGUAGE sql IMMUTABLE STRICT AS $$ SELECT valor * 2 $$;
-- positivo: resultado esperado 8
SELECT exemplo.dobro(4);
-- negativo de contrato: NULL deve produzir NULL
SELECT exemplo.dobro(NULL) IS NULL;
```

Adapte nome, schema, tipos, invariantes, privilégios e autorização. Crie por [migration incremental](migration.md); não altere migration aplicada. Prove positivo e erro ou negação de domínio com assertions no runner escolhido, rollback, concorrência e isolamento quando aplicáveis. Os SELECTs acima são exemplos manuais; resultados precisam ser conferidos. T2 é necessário para declarar comportamento PG18. Revise com o [checklist](../design-review.md) e registre a [prova](prova.md).
