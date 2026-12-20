<!-- impact: ddl -->
# Identidade e lifecycle: contrato proposto T0

Este contrato especifica `enforce-domain-invariants/1.1`; não instala DDL nem comprova aplicação no PostgreSQL. O catálogo legível por máquina e exemplos estão em [domain-identity.json](../../database/ddl/domain-identity.json). Contexto geral: [README.md](../../README.md); especificação normativa: [DOM-A](../../openspec/changes/enforce-domain-invariants/specs/domain-invariants/spec.md). Os exemplos em Python são um modelo independente de banco, não evidência T2.

## Compatibilidade de identidade

Novas referências são `<prefixo>_<uuid>` com UUIDv7 real, prefixo ativo e associação prefixo/entidade imutável e não reutilizável. Referência histórica válida com UUID de outra versão continua resolvível, mesmo após desativação do prefixo; desativação impede novas criações, não leitura histórica. IDs legados opacos exigem alias persistente e inequívoco para a identidade histórica, sem convertê-los arbitrariamente em UUID nem alterar os identificadores emitidos. Um prefixo desconhecido ou referência inválida não cria nem identifica outra entidade. A migração deverá inventariar aliases e colisões antes de impor a regra; a compatibilidade depende desses dados e não é demonstrada aqui.

## Autoria, concorrência e transições

Toda mutação efetiva exige principal validado (humano, serviço, scheduler ou importação autorizada); ausência é erro, sem mutação. A entrada não escolhe o ator de execução. Importação pode preservar origem histórica separada, mediante autorização, sem se passar por esse ator. Criador é imutável; último ator é o principal corrente. Uma escrita compare-and-swap com versão vigente avança a versão uma única vez; versão obsoleta gera conflito estável e nenhuma alteração. Falhas e rollback não avançam versão. A e B editando a mesma versão não podem ambos vencer.

Criação comum inicia `deleted=false`, campos de exclusão nulos e `active` conforme contrato da entidade. Exclusão autorizada usa relógio transacional, registra o principal validado, marca `deleted=true`, desativa e preserva identidade e histórico. Se estava ativo, fecha o intervalo de atividade com `deactivated_at` igual ao instante transacional da exclusão; se já estava inativo, preserva o `deactivated_at` anterior. A auditoria transacional registra o estado anterior à exclusão (BR-PRESTATE). A leitura operacional padrão retorna somente ativos não excluídos; acesso a demais estados exige autorização. Repetir a mesma chave de idempotência, no mesmo escopo, principal e operação, com a mesma intenção canônica incluindo alvo, devolve o resultado confirmado sem incrementar nem emitir outro evento. Mesma chave com intenção diferente é conflito. Exclusão, edição e restauração concorrentes disputam a mesma versão, exceto replay confirmado.

Restauração exige permissão e versão vigente, verifica atomicamente a política de unicidade natural declarada pela entidade e mantém UUID. Se a chave estiver ocupada, retorna conflito sem mutação; caso contrário limpa os campos de exclusão, registra histórico na mesma transação e restaura **inativo**, preserva o `deactivated_at` anterior e incrementa uma vez; não abre novo intervalo de atividade. Ativação é comando separado; uma restauração que solicite ativação é recusada sem mutação; falha de auditoria reverte tudo. Objeto fora do escopo é tratado como ausente. Dependentes ativos bloqueiam por padrão até política específica declarada; expurgo é operação distinta.

| Aspecto | DDL atual | Lacuna e alvo |
|---|---|---|
| Referência | `base/0004_public_id.sql` formata/analisa UUID e consulta registro, inclusive inativo. Registro permite atualizar mapeamento; parser não testa versão. | Validar UUIDv7 apenas para novas criações; preservar referências históricas e associação imutável; tratar aliases. Resolver não comprova existência da linha. |
| Ator | `base.current_actor_id()` retorna contexto ou NULL; `touch_updated_at` usa `coalesce` com valor recebido. | Validar principal, impedir spoofing e preservar criador; não presumir que contexto arbitrário seja autenticado. |
| Versão | `increment_version` incrementa em UPDATE quando instalado. | Garantir CAS atômico, exatamente um mecanismo e nenhuma alteração em falhas/replays; helper isolado não implementa CAS. |
| Exclusão/restauração | `mark_deleted` e `mark_restored` apenas produzem JSON; restauração proposta pelo helper ativa imediatamente. | Comandos transacionais com escopo, auditoria, idempotência e unicidade; restauração inativa. Helpers não aplicam transição. |

Execute `python3 scripts/test-domain-identity.py` a partir da raiz. Os vetores positivos e negativos verificam o modelo T0 e não substituem testes com transações, concorrência real, RLS, migração de dados ou auditoria no banco. Erros nomeados no JSON são categorias de contrato propostas; o mapeamento a SQLSTATE/HTTP será definido na implementação.
