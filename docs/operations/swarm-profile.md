<!-- impact: infra -->
# Perfil Swarm PG18

`scripts/swarm-profile.py` gera YAML a partir de `docker/postgres18.portainer.stack.yml`, sem acessar Docker, registry ou fazer deploy. A saída conserva healthcheck, porta, rede e volume externos, interpolação de senha e demais opções da stack; substitui a imagem no release e os parâmetros de recursos e diagnóstico no comando PostgreSQL. Requer Python 3 e PyYAML. A stack histórica, com buffers de 3 GB e limite de 2560 MB, não é um perfil válido para promoção.

O perfil local usa a imagem local e números ilustrativos, não homologados para produção:

```sh
python3 scripts/swarm-profile.py --profile local > /tmp/pg18-local.yml
python3 scripts/test-swarm-profile.py
```

Para release, todos os valores são obrigatórios. O exemplo ilustra o formato: o digest deve ser substituído pelo digest efetivamente testado, disponível no registry e compatível com a arquitetura do nó. A referência exige registry explícito com hostname em minúsculas, porta numérica opcional de 1 a 65535 e caminho de repositório em minúsculas sem segmentos vazios; aceita tag opcional seguida do digest `sha256`. Literais IPv6 não são aceitos pelo gerador. Guarde também o digest anterior e a evidência de compatibilidade para retorno.

```sh
python3 scripts/swarm-profile.py --profile release \
  --image 'registry.example/db@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' \
  --memory-mib 2048 --shared-buffers-mib 256 --work-mem-mib 2 \
  --maintenance-work-mem-mib 64 --max-connections 40 --pool-connections 25 \
  --dedicated-connections 5 --admin-connections 8 --parallel-workers-per-gather 2 \
  --autovacuum-workers 3 --overhead-mib 512 --margin-mib 256 --cpus 2.5 \
  > /tmp/pg18-release.yml
```

O limite de memória e todos os valores terminados em `-mib` usam MiB. O cálculo conservador declarado é `shared_buffers + max_connections × work_mem × (1 + parallel_workers_per_gather) + autovacuum_workers × maintenance_work_mem + overhead + margin`; deve caber no limite, e `shared_buffers` deve ser estritamente menor. A soma dos máximos simultâneos de todos os pools, conexões dedicadas e reserva administrativa deve caber em `max_connections`. A reserva é aplicada como uma conexão de superusuário e as demais como `reserved_connections`; configure as permissões PostgreSQL necessárias para o acesso administrativo. `pool_connections` e `dedicated_connections` são declarações para validação, não configuram aplicações ou PgBouncer. LISTEN persistente exige conexão de sessão dedicada.

A estimativa supõe uma operação `work_mem` por conexão e por worker paralelo. Uma consulta pode usar múltiplas operações, e processos de manutenção, extensões e outras alocações também consomem memória; dimensione `overhead` para a carga real. O gerador configura `log_duration`, mensagens a partir de warning, não registra instruções normalmente e desativa a inclusão de SQL em erros abaixo de panic. Mensagens PostgreSQL e extensões ainda podem conter dados sensíveis: controle acesso, retenção e sanitização dos logs. Isto não comprova correlação de request_id nem todos os requisitos de observabilidade.

A validação é apenas T0: sintaxe dos valores e orçamento declarado, sem comprovar disponibilidade ou origem do digest, arquitetura, configuração efetiva ou segurança dos logs. Antes de qualquer promoção, ainda é necessária prova T2 em ambiente isolado com healthcheck, carga representativa, pico de RAM, margem, planos paralelos, erros, reinícios e ausência de OOM, além das provas de pool, logs e rollback. O script não promove nem altera serviços.
