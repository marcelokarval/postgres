# Laboratório sintético de prontidão

<!-- impact: governance contracts infra -->

Esta é a preparação da tarefa 2.1 de [prontidão](../../openspec/changes/verify-platform-readiness/tasks.md). Não inicia API, banco, fila, worker, cron nem ambiente externo. Não é teste de carga real, evidência T2, aprovação de orçamento ou decisão de release. A integração depende dos marcos do plano; clone limpo e execução ponta a ponta pertencem às tarefas 2.2 e 2.3.

A partir de `examples/fastapi`, gere planos offline e obtenha o hash do JSON canônico:

```sh
python -m readiness.lab --profile small --seed 42 > /tmp/readiness-plan.json
python -c 'import hashlib, json; p=json.load(open("/tmp/readiness-plan.json")); print(hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest())'
python -m unittest discover -s tests -p test_readiness.py
```

`small` define 100 itens, 300 operações em 60 segundos e concorrência planejada 4; `medium`, 1.000 itens e 3.000 operações em 300 segundos, concorrência 12. A semente inteira entre 0 e 4.294.967.295 fixa UUIDs e seleção dos itens baseada em SHA-256. Cada plano distribui igualmente leituras, escritas e enfileiramentos, com offset em milissegundos e referência a item sintético. O arquivo é um **plano**, não envia ou executa operações; offsets e concorrência devem ser respeitados pelo executor futuro. Mesmo perfil, semente e versão do gerador produzem os mesmos bytes canônicos. IDs UUIDv5 identificam apenas fixtures e não são uma proposta de chave primária de produção nem representam pessoas ou dados reais. Os perfis sintéticos `small` e `medium` são independentes dos perfis Swarm `local` e `release`.

Os limites por perfil estão em `readiness/lab.py`, com unidade no nome e direção explícita: latência P50/P95/P99 em ms, throughput mínimo em operações/s, RAM máxima em MiB, WAL em MiB por janela, maior espera de lock em ms, maior atraso de autovacuum em s, pico de conexões usadas do pool e maior atraso de fila em s. Os pisos de throughput coincidem com a carga planejada por segundo e pressupõem conclusão de 100% das operações na janela; não são taxa medida nem garantem que os limites possam ser atingidos. São **propostas ilustrativas**, não metas aprovadas. Antes de executar carga real, responsável deve aprovar orçamento adequado ao ambiente, definir coleta e semântica das métricas, SHA, digest, recursos, warm-up, janela, perfil e plano imutável, além de registrar alterações. Valores ausentes, inválidos, fora do orçamento ou percentis fora de ordem (P50 ≤ P95 ≤ P99) geram bloqueio sintético com métrica e responsável; `within_proposed_budget` nunca libera promoção.

Para cada agente novo, `agent_durations` calcula segundos desde um único início até o primeiro mock, primeira chamada SDK e ambiente pronto, usando timestamps ISO 8601 com fuso. Marque início e marcos somente quando ocorrerem e associe evidências sanitizadas, SHA e ambiente; marcos ausentes ficam `null` e `incomplete`, sem arredondar para sucesso. Agentes são identificadores sintéticos, sem dados pessoais. A função aceita observações fornecidas: não executa nem confirma que marcos ocorreram. Relate dependências não documentadas e repita o handoff em clone limpo.

O adaptador futuro deve definir conversão explícita de `item_id` sintético para `public_ref` e identidade/workspace, além de corpo e chave de idempotência para criação. O mock FastAPI atual expõe criação por POST, não uma operação genérica de update; `write` é um cenário abstrato ainda sem esse mapeamento. O cenário `enqueue` também não representa uma chamada de fila existente. Não reutilize IDs de fixture como chaves persistidas. A contagem de throughput deve usar operações concluídas dentro da janela; planeje e reporte separadamente qualquer drenagem posterior, sem incluí-la na taxa da janela.

A comparação offline de `compare_budget` testa unicamente dados fornecidos e orçamento proposto. A homologação real exige API, SDK e worker sobre o mesmo dataset, métricas obrigatórias, resultados e evidências por SHA/digest/perfil, e bloqueio quando faltar teste ou limite. A preparação não comprova isolamento, capacidade, backup/PITR ou AIO; não altera volumes nem solicita serviços.
