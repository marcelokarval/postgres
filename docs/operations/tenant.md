# Candidato de isolamento por tenant

<!-- impact: ddl lab -->

Este guia registra o desenho e laboratório de `enforce-domain-invariants/2.1`. O SQL em [0012_tenant.sql](../../database/candidates/tenant/0012_tenant.sql) é aditivo, isolado e não está no instalador. Não altera tabelas, grants ou políticas existentes. Não autoriza a exposição das tabelas atuais; a classificação abaixo é uma decisão de desenho para revisão, não uma garantia implementada nelas.

## Classificação da base existente

O inventário considera `database/ddl/base` e `database/ddl/projects/prop4you` (não o esquema interno da distribuição Supabase). Um grupo inclui todas as tabelas do schema ou prefixo indicado. Global não significa público. Onde o DDL não demonstra titularidade inequívoca, o grupo permanece restrito até a decisão e migração de dados; nenhuma fachada de cliente é concedida por esta classificação.

| Owner lógico e objetos | Classificação proposta | Operações e acesso atual neste candidato |
| --- | --- | --- |
| `base.ddl_migrations`, `base.extension_install_results`, `base.public_id_prefix_registry` | Global administrativo | Instalação e manutenção apenas pelo operador; sem acesso de cliente. |
| `audit.log`, `realtime.event_outbox`, `realtime.event_acks` | Misto/por tenant a determinar por evento; administrativo enquanto não classificado | Sem acesso de cliente; `tenant_id` opcional não garante isolamento. Filas, eventos e auditoria precisam de autorização e retenção próprias. |
| `prop4you_provider.*` | Catálogo global de provedores e classes | Operação interna; sem concessão de leitura pública. |
| `prop4you_leadfinder.*` | Dicionário canônico e suas evidências/promoções compartilhados controlados | Curadoria interna; sem acesso de cliente. Evidências e sinais exigem revisão de dados sensíveis. |
| `prop4you_matrix.*` | Mapeamento e artefatos compartilhados controlados; sessões e evidências com escopo ainda não demonstrado | Curadoria interna; sem acesso de cliente até definir titularidade e políticas por artefato. |
| `prop4you_sourcehub.*` | Ingresso e linhagem: escopo por tenant/compartilhado ainda não demonstrado | Restrito; não presumir que corpus ou DTO são globais; requer vínculo e migração antes da exposição. |
| `prop4you_leadfinder_group.system_area*` | Geografia global controlada; resultados de feed exigem revisão da proveniência | Curadoria interna; sem acesso de cliente neste candidato. |
| `prop4you_leadfinder_group.projection_policies`, `canonical_jsonschema_envelopes`, `global_item_markers` | Catálogos/marcadores globais controlados | Curadoria interna; sem acesso de cliente. |
| Demais `prop4you_leadfinder_group.*`, incluindo staging, materialização, grupos, feedback e revisões | Compartilhado controlado ou por tenant ainda não demonstrado | Restrito; especialmente votos de usuários e dados operacionais não devem ser presumidos globais. |
| `domain_candidate.entity`, `domain_candidate.audit` da candidata 0011 | Exemplo isolado sem tenant | Não expor: não recebe RLS desta candidata. |
| Novas entidades de organização/workspace | Por tenant, organização ou workspace conforme contrato futuro | Não existem nesta base; sem exposição até titularidade, identidade, RLS, chaves e migração aprovadas. |

Views, materializações, funções, filas e eventos derivados herdam a classificação mais restritiva de suas fontes até revisão explícita. O princípio de não publicação de objeto sem classificação é operacional neste desenho, não um bloqueio automático de DDL.

## Contrato do laboratório

O schema privado `tenant_candidate` e a fachada `tenant_candidate_api` pertencem a `tenant_candidate_owner` (`NOLOGIN`, `NOBYPASSRLS`). Um instalador privilegiado cria os papéis e objetos. Apenas administradores confiáveis podem administrar owners, membros, login roles e `principal_scope`; não conceda membership do owner ao cliente. Superusuário e papéis `BYPASSRLS` contornam a proteção e não são clientes. O banco/pool deve autenticar cada login individualmente e impedir que um tenant use as credenciais de outro. `session_user` identifica o login e é mapeado a exatamente um tenant; `SET ROLE` ou `app.tenant_id` não muda essa identidade. Login compartilhado de gateway/pool, seleção de organização, workspace, autorização delegada e autenticação por JWT não são suportados. Não usar este mecanismo com PostgREST de login compartilhado.

| Papel | Leitura privada e geografia | Escrita privada | Tabelas brutas/administração |
| --- | --- | --- | --- |
| `tenant_candidate_reader` | Somente fachada e tenant mapeado; catálogo global comum | Negada | Negada |
| `tenant_candidate_writer` | Somente fachada e tenant mapeado; catálogo global comum | `put_record` apenas no tenant mapeado | Negada |
| Sem grant ou login sem mapeamento | Negada | Negada | Negada |
| `tenant_candidate_owner` | Dono não autenticável; RLS forçada no registro privado | Executa funções da fachada sujeitas à RLS | Gestão somente por instalador confiável |

`private_record` tem RLS `FORCE` com `USING` e `WITH CHECK` para o owner não privilegiado. As funções `SECURITY DEFINER` fixam `search_path`, obtêm tenant do login autenticado, não aceitam tenant do cliente, revogam `PUBLIC` e retornam apenas colunas previstas. `principal_scope` é privado; a função falha fechada se não há mapeamento. `global_area` é um exemplar global, não o catálogo real. A fachada não dá `USAGE` no schema privado ou grants em tabelas ao cliente. O owner e o instalador continuam parte da fronteira confiável; `FORCE RLS` não limita superusuários.

## Verificação e limites

Na raiz do repositório, com as dependências de `packages/karval-pglite` instaladas, execute `node packages/karval-pglite/tenant-candidate.mjs`. O teste local cria fixtures A/B, testa leitura e escrita isoladas, leitura global, falsificação de `app.tenant_id`, negação de tabela bruta, escrita por leitor e identidade ausente; os dados de teste são revertidos. A prova é PGlite local (T0), não demonstra login de rede, pooling, concorrência, PG18 real (T2), operação remota, auditoria, status administrativo ou paridade. A tarefa 2.2 e o aceite DOM-B exigem suas próprias provas; antes de qualquer implantação, definir autenticação, segregação e migração dos dados existentes e revisar privilégios do ambiente real.

## Caminho proposto para pool compartilhado

O laboratório acima resolve o tenant pelo `session_user` e, portanto, **não implementa contexto autenticado por transação em um pool compartilhado**. Para esse cenário, uma evolução possível é estabelecer uma fronteira confiável entre o cliente e um adaptador de identidade que autentica cada requisição, valida o vínculo do principal à organização e ao workspace solicitado e é o único autorizado a inicializar o contexto no banco. O cliente não recebe credenciais SQL nem permissão para executar SQL arbitrário, inicializar contexto, assumir o papel do adaptador ou alterar o armazenamento do contexto. O banco confia nesse adaptador; se ele for comprometido ou aceitar identidade forjada, o isolamento deixa de ser garantido.

Um desenho concreto a implementar e revisar antes do uso é:

1. O adaptador autentica a requisição e resolve principal, tenant, workspace e `request_id` a partir de credenciais verificadas e vínculos autorizados, rejeitando ausência, expiração ou vínculo inválido. O tenant solicitado é apenas uma seleção a validar, nunca prova de autorização.
2. Após obter uma conexão do pool, inicia `BEGIN` e chama uma função de inicialização restrita ao papel do adaptador. Essa função registra os valores validados em tabela privada, identificando-os pela conexão e pela transação corrente; permite uma única inicialização por transação e nega substituição ou troca de escopo. Os papéis de operação não podem gravar diretamente nessa tabela ou chamar o inicializador.
3. As funções de domínio e políticas consultam o registro privado da **transação corrente**, falhando antes da consulta se ele estiver ausente ou inválido. Elas não usam `app.tenant_id`, JWT ou outra GUC fornecida pelo cliente como autoridade. O projeto final precisa proteger a chave de transação contra reutilização de conexão/identificador, definir o ciclo de vida de registros e limitar crescimento, inclusive após falhas.
4. O adaptador executa a operação no mesmo vínculo e transação, então faz `COMMIT` ou `ROLLBACK`; nunca devolve uma transação aberta ao pool. No commit, o contexto anterior deixa de ser elegível para qualquer transação seguinte; no rollback, sua criação é revertida. Registros persistentes eventualmente necessários para implementação devem ser inacessíveis a outras transações e removidos com segurança. Na próxima requisição, mesmo na mesma conexão física, é obrigatória uma nova inicialização autenticada, inclusive para trocar de tenant.

Essa proposta não altera o DDL atual nem prova isolamento do pool; a implementação precisa definir precisamente transação, permissões, concorrência, limpeza e como o adaptador recebe e valida a identidade. Para **2.2**, exercitar papéis reais, leituras, comandos, views e status operacional com duas organizações e a mesma conexão reutilizada, alternando A/B após commit e rollback, além de ausência, inicialização repetida, troca indevida, identidade inválida e tentativa de forjar GUC ou acessar o inicializador/tabelas privadas. Para **2.3**, anexar evidências de ponta a ponta de que cada consulta e auditoria observa apenas principal, tenant e `request_id` da transação correspondente, inclusive após erros e reutilização da conexão. Essas provas permanecem pendentes e incluem PostgreSQL 18 real no nível exigido pela especificação.
