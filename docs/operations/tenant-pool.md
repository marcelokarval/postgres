# Candidato de contexto transacional para pool

<!-- impact: ddl lab -->

O laboratório de `enforce-domain-invariants/2.2` adiciona [0014_pool.sql](../../database/candidates/tenant/0014_pool.sql), isolado e fora do instalador. Não modifica nem protege as tabelas existentes. Complemente com a classificação e os limites em [tenant.md](tenant.md). A execução nativa requer instalador privilegiado e cluster descartável: os papéis são globais ao cluster, mesmo quando o teste usa um banco específico. Os nomes dos papéis são exclusivos do laboratório.

## Fronteira de confiança

Um adaptador confiável autentica **cada requisição** fora do banco, valida credenciais, expiração e autorização e determina principal, tenant, workspace e request ID. O adaptador é a única entidade com acesso ao inicializador; seus argumentos são afirmações confiáveis, não autenticação feita pelo SQL. A tabela privada de vínculos, mantida por administrador confiável, confere a associação exata informada, mas não verifica credenciais nem revoga uma transação já inicializada. Não conceda ao cliente credenciais SQL, execução arbitrária, acesso ao pool, ao adaptador, ao owner ou ao administrador. Comprometimento do adaptador ou credenciais incorretamente validadas podem quebrar o isolamento. Superusuários e papéis `BYPASSRLS` ficam fora da fronteira de proteção; owner é `NOLOGIN NOBYPASSRLS` e não deve ser concedido a clientes.

O instalador provisiona os papéis sem login `pool_candidate_adapter`, `pool_candidate_reader` e `pool_candidate_writer`. O adaptador de produção precisaria de credenciais protegidas e membership apropriada para assumir os papéis de inicialização e operação; nenhum desses logins ou memberships é criado pelo candidato. O leitor recebe somente a view, leitura e status; o escritor também recebe o comando. Nem eles nem o adaptador recebem acesso a tabelas privadas. O adaptador é confiável para escolher o papel de operação autorizado; este exemplo não implementa uma matriz de permissões por principal. Negar criação em schemas confiáveis e restringir administração de papéis são responsabilidades da implantação.

## Ciclo de uma requisição

1. Autenticar e autorizar o principal e a seleção de tenant/workspace no adaptador, obter uma conexão e iniciar `BEGIN`.
2. Como `pool_candidate_adapter`, chamar `pool_candidate_api.initialize(principal, tenant, workspace, request_id)` exatamente uma vez. Falhas de identidade, vínculo ou request ID interrompem a requisição. O contexto não vem de GUC, JWT arbitrário ou parâmetros das funções de domínio.
3. Assumir localmente o papel de leitura ou escrita autorizado e chamar a fachada, na mesma conexão e transação. Funções e view exigem contexto; RLS `FORCE` aplica tenant e workspace também ao owner das funções. O status apresenta somente o contexto corrente e a contagem de seu escopo. O comando registra principal e request ID em auditoria privada.
4. Confirmar ou reverter e garantir que o pool nunca devolva uma transação aberta. Em toda reutilização iniciar uma nova transação e repetir a autenticação e inicialização. Após qualquer erro, seguir a semântica transacional do PostgreSQL e reverter antes de devolver a conexão.

O contexto privado é indexado pelo XID de 64 bits com época e PID do backend. A inserção é transacional e uma trigger de constraint adiada remove a linha no commit; o rollback desfaz inserção, mudanças e auditoria. Uma marca por advisory lock transacional impede reinicialização mesmo se `SET CONSTRAINTS ALL IMMEDIATE` antecipar a limpeza. Antecipar constraints pode encerrar o contexto antes do commit: as operações seguintes falham fechadas; aplicações não devem fazê-lo. O XID qualificado evita reutilização comum entre transações, o PID vincula a sessão e o lock termina com a transação. O namespace de advisory lock deste laboratório é reservado; SQL arbitrário pode causar negação de serviço e não faz parte do contrato. O mecanismo depende das garantias de atomicidade e ciclo de vida do PostgreSQL, não de um serviço de limpeza externo.

## Verificação

Na raiz, instale as dependências de `packages/karval-pglite` e execute:

```sh
node packages/karval-pglite/pool-candidate.mjs
```

O runner cria banco PGlite efêmero e executa [test_pool.sql](../../database/candidates/tenant/test_pool.sql): papéis efetivos, A/B na mesma conexão após commit e rollback, view, comando, status e auditoria; ausência de contexto, vínculo inválido, tentativa de troca, inicialização repetida, GUC forjada, privilégios negados e escrita cruzada sob RLS. O teste faz commits; em PostgreSQL nativo, use-o apenas em cluster descartável, pois os papéis criados são globais ao cluster. A prova local não comprova autenticação real do adaptador, pool de rede, concorrência, revogação em tempo real nem paridade PostgreSQL 18. A execução independente em PG18 nativo e a prova ponta a ponta da tarefa 2.3 continuam necessárias antes de qualquer alegação de aceite T2 ou uso operacional.
