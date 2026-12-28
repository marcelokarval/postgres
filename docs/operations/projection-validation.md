<!-- impact: ddl governance -->
# Validação estática DOM-D (4.2)

Na raiz do checkout execute, com Python 3 e biblioteca padrão:

```sh
python3 -m unittest discover -s database/tests/domain17 -p 'test_projection_contract.py' -v
```

É uma verificação **T0 offline**, sem conexão nem execução de SQL. Ela compara a política JSON com as sete chaves, números e obrigatoriedade canônicos e rejeita, em memória, remoção, duplicação, chave desconhecida, nulo, gate opcional e tipos incorretos (inclusive booleano no número e número no booleano). Também exige fragmentos específicos dos DDLs e das provas; para cada fragmento há mutações negativas em memória que demonstram detecção da remoção e de sua presença apenas em comentário. O filtro textual cobre comentários simples de linha e de bloco sem aninhamento; não cobre comentários aninhados nem interpreta strings SQL. Não é parser SQL. O teste não interpreta SQL, não certifica que os fragmentos são executáveis ou suficientes e não executa os cenários T2. Uma alteração legítima exige rever semanticamente fonte, provas e guardas, não apenas atualizar strings.

| Tema | Fontes e cobertura verificada | Limite ou achado |
|---|---|---|
| Reprocessamento | LFG `0001`, `0002`, `0003` e teste `domain18.sql` | Unicidade por publicação, por par run/candidato e por resultado; a prova reaplica seeds e compara contagens. Não prova retomada por item nem identidade entre runs: o grupo é derivado do resultado, que pode mudar com o run. `ready_for_review` é aceito no staging e não equivale a promoção final. |
| Gates | `projection-policy.v1.json`, LFG `0006`, candidato `0008` e `domain18.sql` | A prova histórica reproduz aceitação com seis gates. O candidato isolado testa sete, chave desconhecida e bloqueio; não está no manifesto, não autentica evidências nem impede escrita direta. Não confundir aprovação declarada com aprovação semântica. |
| SystemArea/SRID | LFG `0007`, candidato `0009` e `geo18.sql` | Há cenários de identidade por provider, autocomplete, SRID 4326, rejeição de centro/SRID inválidos e preservação. O DDL histórico aceita bbox fora dos limites; o candidato isolado exercita limites, valores não finitos e bbox parcial, sem corrigir dados existentes nem limitar escrita direta. |
| Planos | `domain18.sql` e `geo18.sql` | As provas verificam nomes de índices em `EXPLAIN` com `enable_seqscan=off`: elegibilidade sob plano forçado, não escolha natural, latência ou escala. |
| Auditoria e retenção | base `0008_audit_log.sql`, candidatos `0010`/`0011`, `domain18.sql` e `retention20.sql` | A base aceita valor privado sintético em `changes`. O candidato de minimização limita apenas `changes`/`metadata`, não limpa histórico ou outros campos. O candidato de retenção seleciona IDs sob corte aprovado e holds, sem apagar; datas são sintéticas e não constituem política aprovada. |

Os caminhos LFG acima estão em `database/ddl/projects/prop4you/leadfinder_group/`; candidatos em `database/candidates/projections/`; provas em `database/tests/domain17/`; política em `docs/schemas/prop4you/lfg/`. Para a investigação executável e suas condições, consulte [domain18](domain18.md), [audit19](audit19.md) e [domain17](domain17.md). As provas registradas nesses documentos são históricas; este comando não as reexecuta. PostGIS ausente pode deixar o trecho espacial como `UNVERIFIED`; não converter isso em sucesso espacial.

O manifesto prevê **T0 para 4.2**: o aceite dessa tarefa pode reconhecer a validação estática dentro dos limites aqui descritos, após registro da evidência e duas revisões independentes, técnica e semântica, conforme a governança. O teste, por si só, não aceita tarefa alguma. Este guia registra os limites da validação e os requisitos para seu aceite: commit de implementação, artefato de resultado registrado com comando, esperado, observado, ambiente e hash, registro de escopo e as duas revisões vinculadas ao mesmo commit e evidência. Os resultados históricos citados não substituem essa evidência T0. Para o status corrente, consulte o [catálogo de progresso](../../openspec/coverage/progress.json).

O manifesto prevê **T2 para 4.3**, com os cenários DOM-D positivo e negativo. Permanecem necessárias provas em PG18 isolado da distribuição e versão efetivamente pretendidas, com PostGIS exigido, reprocessamento operacional por item e concorrente, identidade e linhagem entre runs, gates e revisão de evidências, planos representativos, papéis/RLS e política de minimização, retenção e legal hold aprovada. Candidatos opt-in não integram automaticamente o manifesto. Aceitar 4.2 em T0 não aceita 4.3, DOM-D ou T2; resultados e revisão independente devem seguir a governança antes de qualquer aceite.
