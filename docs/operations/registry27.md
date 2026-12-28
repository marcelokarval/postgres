<!-- impact: events governance contracts -->
# Registry e pré-condição PGMQ: preparação offline

A tarefa 1.1 de `deliver-durable-events` tem um modelo sintético em `workers/events_lab/contracts.py`. `Registry` registra adaptadores explícitos por par `(kind, version)`, rejeita duplicatas e valida o envelope resultante: identidade do schema, ID, tenant, correlação e referência não vazios e data com fuso. Payload inválido ou versão desconhecida resulta em `Quarantine`; o adaptador deve validar os campos específicos de sua versão. O modelo não persiste o registro ou mensagens de quarentena e não substitui validação de schema de produção.

`require_pgmq` exige resultado tipado da sonda, versão exatamente igual à esperada e round trip com resultado booleano `True`. Ausência, incompatibilidade, falha de sonda ou resultado ambíguo bloqueiam o fluxo com `CapabilityUnavailable`. `consume_offline` demonstra a ordem: gate, decodificação e só então callback de efeito. Um producer deve aplicar a mesma pré-condição antes de habilitar o envio. A sonda e o callback são injetados; os exemplos usam apenas doubles em memória:

```python
from datetime import datetime, timezone
from contracts import Envelope, PgmqProbeResult, Registry, consume_offline

registry = Registry()
registry.register('lead.changed', 1, lambda p: Envelope(
    1, p['id'], 'lead.changed', datetime(2025, 1, 1, tzinfo=timezone.utc),
    p['tenant'], p['correlation'], p['reference']))
probe = lambda: PgmqProbeResult('1.5.0', True)  # double, não inspeção real
received = []
consume_offline({'kind': 'lead.changed', 'version': 1, 'id': 'e1',
                 'tenant': 't1', 'correlation': 'c1', 'reference': 'lead/1'},
                registry, probe, '1.5.0', received.append)
```

Execute `python3 -m unittest discover -s workers/events_lab -p 'test*.py' -v` na raiz. Os testes verificam versões conhecidas e desconhecidas, envelope inválido, falhas da sonda e ausência de efeito após recusa. A versão do exemplo é ilustrativa, não uma declaração da versão instalada ou compatível.

Isto é preparação offline, não habilita producer, consumidor, extensão ou serviço. O gate ainda precisa ser integrado ao perfil jobs com inspeção real da versão aprovada e smoke de ida e volta em fila de laboratório isolada antes da ativação. Não prova atomicidade, quarentena persistente, runtime PostgreSQL ou cenários T2 BR-QUEUE, BR-ENV e BR-EVVERSION; seus gates e evidências continuam pendentes.
