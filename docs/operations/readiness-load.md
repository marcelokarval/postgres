<!-- impact: contracts infra governance -->
# Preparação offline de carga e tempos por agente

O módulo `examples/fastapi/readiness/lab.py` define dados sintéticos, operações `read`, `write` e `enqueue`, janela, concorrência e limites propostos dos perfis `small` e `medium`. A seleção e os IDs derivam de uma seed de 32 bits; nenhum dado real é necessário. Os valores são ilustrativos, não aprovados para ensaio ou promoção. Este procedimento não executa API, SDK, worker, banco, rede ou carga real e não constitui prova T2.

## Reprodução

Na raiz do repositório, com Python 3:

```sh
python3 -m unittest discover -s examples/fastapi/tests -p test_readiness.py -v
(cd examples/fastapi && python3 -m readiness.lab --profile small --seed 42) > /tmp/readiness-small-42.json
sha256sum /tmp/readiness-small-42.json
```

O arquivo contém JSON canônico seguido de quebra de linha; `plan_sha256` calcula o hash do JSON sem essa quebra. Para validar conteúdo, orçamento, agenda, referências e hash juntos, regenere o plano integralmente:

```sh
PYTHONPATH=examples/fastapi python3 - <<'PY'
import json
from readiness.lab import validate_plan
with open('/tmp/readiness-small-42.json', encoding='utf-8') as source:
    print(validate_plan(json.load(source)))
PY
```

Para `small`, seed 42, o hash canônico esperado é `f49b77c1cb0981fbc1dc0f13ce6e180d988558815a90efdcd3b0b8c6e004ae8f`. Qualquer alteração em dados, agenda, limite ou metadado é rejeitada, mesmo que o hash do conteúdo alterado seja recalculado. O plano deve ser guardado antes de qualquer futuro ensaio, junto à revisão, digest da imagem e ambiente; esses vínculos e a aprovação do orçamento ainda precisam ser estabelecidos para o ensaio real.

## Comparar observações sintéticas

`compare_observations(plan, measurements, agents, owner)` valida o plano, compara todas as métricas obrigatórias aos limites do perfil e retorna valores, pendências com responsável e tempos por agente. Cada entrada de `agents` exige `agent`, `started` e `milestones`; os marcos `mock`, `sdk` e `environment` usam timestamps ISO 8601 com fuso e são medidos a partir do mesmo início. Agentes duplicados são rejeitados. Marcos ausentes e ausência de agentes bloqueiam o relatório; a comparação inclui a diferença entre o maior e menor tempo disponível quando há pelo menos dois agentes. Não há limite aprovado para tempos de agentes, e a diferença não é julgamento de desempenho.

Exemplo inteiramente sintético, executado na raiz:

```sh
PYTHONPATH=examples/fastapi python3 - <<'PY'
import json
from readiness.lab import PROFILES, compare_observations, make_plan
plan = make_plan('small', 42)
measurements = {name: limit for name, (_, limit) in PROFILES['small']['budget'].items()}
agents = [dict(agent='agent-a', started='2026-01-01T00:00:00Z', milestones={
    'mock': '2026-01-01T00:00:05Z', 'sdk': '2026-01-01T00:00:30Z',
    'environment': '2026-01-01T00:02:00Z'})]
print(json.dumps(compare_observations(plan, measurements, agents, 'ops'), indent=2))
PY
```

Métricas ausentes, inválidas, fora do limite ou percentis incoerentes geram pendências; valores inválidos fornecidos são representados como `null` no relatório para permitir JSON válido; métricas desconhecidas e observações malformadas são rejeitadas. `recorded_offline` só descreve a completude dos dados de exemplo e `release_decision` permanece `not_evaluated`. Para OPS-B e BR-LOAD ainda são necessários orçamento aprovado antes do teste, ambiente isolado, evidências vinculadas a SHA/digest, execução real da API e workers, e comparação dos resultados medidos. A reprodução por agente novo em clone limpo e as provas T2 também permanecem pendentes.
