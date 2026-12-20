<!-- impact: infra -->
# Ensaio local de carga do perfil PG18

O ensaio complementa [o gerador de perfil](swarm-profile.md). Ele gera o perfil local e verifica a rejeição de buffers iguais ou superiores ao limite e de imagem de release por tag mutável. Com `--offline`, apenas essas verificações T0 são executadas; não são necessários PostgreSQL, psycopg, Docker ou rede. Requer Python 3 e PyYAML:

```sh
python3 scripts/test-swarm-load.py --offline
```

Para medição, use Linux com `/proc`, Python 3 com PyYAML e psycopg 3, e binários `initdb`, `pg_ctl` e `postgres` da mesma instalação PostgreSQL 18 no `PATH`. Não execute como root. O usuário precisa conseguir criar processos e escutar em `127.0.0.1`. Exemplo com binários já instalados:

```sh
PATH=/caminho/para/pg18/bin:$PATH python3 scripts/test-swarm-load.py
```

O script cria seu próprio diretório temporário privado e cluster descartável, sorteia uma porta local, usa senha aleatória com autenticação SCRAM, restringe o servidor a TCP localhost e encerra e remove o cluster na saída. Se houver corrida pela porta, o início falha: execute novamente. Não aponta para instância existente: o processo remove as variáveis de ambiente `PG*` herdadas antes de iniciar os utilitários e o psycopg, e informa explicitamente `host` e `hostaddr` como `127.0.0.1`. Aplica e confere no servidor todos os parâmetros de recursos e diagnóstico gerados; opções da imagem, extensões preload, volume e limite de CPU e memória do Swarm não são aplicáveis ao PostgreSQL nativo. O teste de saúde é uma consulta SQL, não o healthcheck da imagem.

A carga fixa usa 25 clientes concorrentes, uma tabela de 200.000 linhas e, por cliente, um `EXPLAIN ANALYZE` mais oito agregações. Custos de sessão são ajustados para estimular planos paralelos, portanto a escolha dos planos não representa necessariamente o padrão de produção. O JSON informa planos e workers planejados e efetivamente iniciados, erros dos clientes, linhas de erro/fatal/panic no log, saúde SQL e comparação do instante de início do postmaster antes e depois. O pico é a soma de PSS dos processos descendentes do postmaster amostrada aproximadamente a cada 100 ms durante a carga; páginas compartilhadas são rateadas. Processos que terminam durante a coleta podem não ser capturados, picos entre amostras são perdidos e o preparo dos dados não é medido. O contador de reinícios indica comparação do início antes/depois, não rastreia reinícios individuais; o script não reinicia automaticamente o servidor.

Uma primeira execução local exploratória, separada da medição oficial variável registrada em `openspec/evidence/wave-1-labs/checks.txt`, usou PostgreSQL 18.4 e perfil de 2048 MiB declarado, sem limite de memória imposto, e mediu 112,52 MiB de PSS amostrado em 1,33 s. Foram planejados workers em 25 planos e iniciados em quatro; houve zero erros de cliente, zero linhas de erro no servidor e nenhuma mudança do início do postmaster. Esses valores são observações do ambiente e variam a cada execução. A diferença aritmética para o limite declarado não comprova margem sob cgroup ou ausência de OOM. Este ensaio nativo não é prova T2, não executa a imagem, Swarm, healthcheck real, extensões ou pool real, nem comprova promoção ou os requisitos BR-RAM e DIST-B. São necessárias as provas de carga representativa e margem sob limite real descritas no perfil.
