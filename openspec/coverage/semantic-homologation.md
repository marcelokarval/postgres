# Segunda homologação semântica • Wave 0.1

Baseline revisada: f01aa2c8afb86e223f4abf2d0770dd7b716e4e2f. Decisões D01–D18 ratificadas por Marcelo Karval, dono da decisão de produto. A revisão textual desta rodada é autoral (Codex); não se apresenta como revisão independente, teste de runtime ou nova aprovação de cada texto pelo dono.

## Escopo e resultado

- Preservados os 110 IDs e seus vínculos originais. O catálogo anterior está em [scope-v1.json](scope-v1.json).
- A revisão de cada regra, com decisão, fase, texto normativo e hash do bloco, está em [semantic-review.json](semantic-review.json).
- [Matriz](matrix.md) liga cada uma das 156 regras (46 novas) aos 23 achados, 24 requisitos gerais, decisões e tarefas; 312 cenários detalhados, além dos 48 gerais.
- 18 decisões documentadas em [decisions.md](decisions.md). Nenhum ID anterior foi removido.
- Critério da rodada: a política é determinável, tem owner da decisão, casos positivos/negativos e não depende de interpretação incompatível com outra frente. Aprovada a direção arquitetural. Parâmetros e provas de runtime permanecem abertos, como especificado abaixo. Novo independente parecer sobre o diff pode invalidar esta revisão.

## Resolução das pendências bloqueantes anteriores

| Pendência | Regras e correção | Estado documental |
|---|---|---|
| Distribuição por perfil | EXT, PROFILE distinguem variantes e capacidades obrigatórias | Resolvida |
| Atomicidade e retomada | ATOM, RESUME, LEDGER, NONTRANS separam modos de DDL | Resolvida |
| Identidade histórica | UUID, NATKEY mantêm referências legadas e imutáveis | Resolvida |
| Lifecycle | SD05–SD08, SD11–SD12, DEACTIVATE, PRESTATE, NATKEY, DEPEND, RETENTIONCLASS separam visibilidade, restauração, unicidade e expurgo | Resolvida |
| Escopo e acesso | CTX, RLS, SCHEMA, TENANCY, PRINCIPAL, ACCESS exigem classificação e matriz por entidade/operação | Resolvida; classificação concreta é entrega de Wave 1 |
| JSON e gates | JSON, GATES, EMAIL, PAYCLASS, GATEPOL, GATEEVAL e sete gates individualizados diferenciam política, candidato, publicação e normalização | Resolvida |
| Projeção e auditoria | VIEW, AUDIT, PART, RETENTION, PROJREAD, RETENTIONCLASS regulam watermark, finalidade, retenção e acesso | Resolvida |
| Envio e replay | SEND, FAN, CURSOR, ACK, SCHEDULE, DESTREG, RESYNC, EVVERSION separam fato, destino e progresso | Resolvida; prova T2 obrigatória |
| Estado e prioridade | STATE, PRIO, LEASE, TRANSITIONS, ATTEMPT, FAIRNESS separam domínio e reserva | Resolvida |
| Efeito externo | REDRIVE, EFFECT, EXTERNAL, CALLBACK, CANCEL, WFWAIT, CANCELRACE conciliam desconhecido e conclusão | Resolvida |
| HTTP e ciclo de integração | IDEM, ASYNC, AUTH, UOW, STREAM, KEYRACE, KEYTTL, LOSTCOMMIT, APISTAGE, SSECONTRACT estabelecem 2A/3/2B e contrato | Resolvida |
| Paridade | CAP, DIFF, LABEARLY distinguem suporte por prova e antecipam T1 | Resolvida |
| Governança | TRACE, DONE, SEMANTIC, SCOPECHANGE, EVIDENCE vinculam revisão e evidência | Resolvida |
| Recuperação | ROLLBACK, RECOVERYEFFECT exigem reconciliar antes de reativar | Resolvida |

Os 51 refinamentos e 17 regras anteriormente homologáveis também foram revisados, sem apagar cenários. Registro individual de revisão em JSON é a fonte, e a matriz é sua visão gerada. O conjunto adicional cobre feedback, disputas, os sete critérios de promoção, contratos compartilhados, concorrência e recuperação. Não se afirma exaustividade de módulos futuros da Prop4You.

## Verificação cruzada de fronteiras

- D01/D14: marcos 2A e 1-lab independentes após governança; 3 usa contrato 2A e harness de domínio, não precisa de 2B; 2B exige 3; 5 exige 2B e 4.
- D02/D03/D12: PostgreSQL é autoridade do estado e das invariantes persistentes, FastAPI do transporte e principal validado; nenhuma projeção, mock, SDK, workflow ou fila assume autoridade alternativa.
- D04/D05/D06: transições por versão, restauração inativa, unicidade por política, replay da mesma intenção sem nova versão; identidade pública preservada.
- D07/D08/D09: o fato e o destino têm identidade estável; progresso do consumidor e posse da reserva são distintos. Uma geração cria tentativas, não um novo efeito automaticamente; resultado incerto vai à reconciliação.
- D10/D15: manifesto e ledger versionados, modos de execução separados; perfil sem capacidade obrigatória não recebe promoção.
- D11/D18: JSONB por categoria e versão, evidência bruta separada de DTO; sete gates são condições de promoção, não condição para existência do candidato.
- D13/D14: contrato comum entre mock e real, PGlite limitado a evidências elegíveis; sem substituição da prova real.
- D16/D17: retenção e recuperação são perfis aprovados; evidências históricas não promovem release atual; revisão documental por hash não equivale a execução.

## Definições de implementação derivadas das decisões

### Estado e transições

Campos de lifecycle: ativo = active=true/deleted=false; inativo = false/false; excluído = false/true. true/true é inválido. Criação comum nunca inicia excluída. Desativar e reativar exigem versão e autorização. Excluir fecha atividade, atribui principal e instante e preserva estado anterior em auditoria. Restaurar sempre inativo. Chaves naturais são permanentes por padrão até política diferente aprovada; se reutilizáveis, seguem escopo e unicidade sobre não excluídos. Chaves públicas são permanentes. Comandos sem alteração de estado não inventam mutação, evento ou versão. Registro fora de escopo é ausente.

### Intenção assíncrona

| Origem | Condição | Destino |
|---|---|---|
| queued | data elegível e despacho confirmado | ready |
| ready | reserva atual adquirida | in_progress |
| in_progress | falha transitória confirmada e orçamento de tentativas | retry_wait |
| retry_wait | nova elegibilidade e despacho | ready |
| in_progress | aceite externo correlacionado | waiting_external |
| in_progress / waiting_external | perda da confirmação ou prazo | reconciling |
| reconciling | sucesso comprovado | succeeded |
| reconciling | falha transitória comprovada, tentativas disponíveis | retry_wait |
| in_progress / waiting_external / reconciling | falha definitiva comprovada ou falhas confirmadas esgotadas | failed |
| in_progress / waiting_external / reconciling | efeito ainda indeterminado, revisão humana necessária | blocked |
| queued / ready / retry_wait / blocked | cancelamento autorizado e ausência comprovada de efeito pendente | cancelled |
| in_progress | cancelamento confirmado antes do efeito e reserva atual | cancelled |
| in_progress / waiting_external | sucesso confirmado | succeeded |

Terminais não regridem; nova geração autorizada é registro associado, sem reescrever a conclusão histórica. Superseded só pode representar intenção substituída sem efeito pendente, com vínculo explícito à substituta. Em espera/reconciliação, pedido de cancelamento é anotação até confirmação. Para blocked por efeito desconhecido, avaliação autorizada retoma reconciling sem reenviar. Todas as transições usam versão, principal e motivo auditável; status de reserva/ACK/DLQ não é status de negócio.

A seleção de prioridade ocorre uma vez no protocolo de despacho por intenção/destino/geração, respeitando not_before e envelhecimento declarado. Para intenção imediatamente elegível, a transação de comando usa o mesmo protocolo de publicação atômica; atrasadas persistem para o despachante. PGMQ não redefine prioridade de negócio. Uma publicação imediata não promete ordem estrita entre transações concorrentes; prioridade é seleção entre intentos já elegíveis sob o mesmo despachante. Não avançar cursor além de pendências sem reconciliação. A garantia de transporte é entrega pelo menos uma vez, sem promessa de efeito externo exactly-once.

### Identidade e contratos

Chave de comando: principal, escopo organizacional/workspace quando aplicável, operação e idempotency_key. Alvo e corpo normalizado pelo contrato fazem parte da intenção comparada; reutilizar a chave para outro alvo conflita. Revalidar acesso no replay. Uma tentativa tem identidade distinta do efeito; a geração conserva referência de efeito original até política aprovada de operação nova. Timeout de commit não prova rollback.

HTTP: 201 criação, 202 aceite durável (simulado explicitamente em mock), 401 identidade, 403 permissão de endpoint, 404 inexistente ou fora de escopo, 409 conflito, 422 contrato de entrada, 429 cota com Retry-After, 503 dependência obrigatória e 500 inesperado sanitizado. Cursor de paginação representa leitura atual, não snapshot estável; o fluxo de resync de eventos tem snapshot/checkpoint separado. Contratos compartilhados usam composição; contexto de identidade interno não vira DTO público. SSE recebe protocolo suplementar versionado.

### Classificação de dados e capacidades

Toda entidade tem owner e política de escopo (global, organização, workspace ou compartilhamento controlado). Geografia de referência pode ser global conforme catálogo, mas registros brutos de provider e projeções derivadas não são automaticamente públicos. O catálogo por entidade/operação é a saída de Wave 1; ausência de classificação impede exposição. PII não se deduz somente da origem. Registros de feedback seguem escopo, identidade de contribuição, quórum de três usuários e dois workspaces, baixo risco, ausência de disputa e auditoria. Política de promoção referencia as sete chaves de docs/schemas/prop4you/lfg/projection-policy.v1.json.

Cada extensão declara variante, perfil, versão, estado disponível/criada/preload/funcional e prova. Base reaproveitável pode dispensar PGMQ; jobs exige PGMQ operacional. Runtimes T0/T1/T2 têm evidências separadas. T1 não prova concorrência real nem operações de produção.

## Parâmetros delegados, gates e responsáveis

| Parâmetros | Responsável | Antes de | Evidência |
|---|---|---|---|
| Minor, versões de extensões e variantes obrigatórias | Infraestrutura | promoção Wave 1 | catálogo e smoke/regressões |
| RAM, pools, logs, vacuum, WAL, AIO | Infraestrutura/Operações | carga e promoção do perfil | orçamento e medições em digest |
| Lifecycle, chave natural, escopo, relacionamentos, permissões por entidade | Banco + owner de domínio | publicar DDL/fachada | manifesto, decisões por entidade, casos T2 |
| Limites categoria JSON, email, regiões e extratores | Banco + owner de domínio | publicar contratos de domínio | fixtures representativas e casos de fronteira |
| Cotas, paginação, erros, compatibilidade e TTL de chave | API + owner de contrato | marco 2A e integração 2B | contrato versionado, mock e T2 |
| VT, max_attempts, backoff, idade elegível, reconciliação e retenção de cursor | Assíncrono + owner de contrato | habilitar workers/stream | catálogo e testes concorrentes T2 |
| Política de retenção, bloqueios, expurgo, RPO e RTO | owner de dados/Operações | ensaio e aceite Wave 5 | parâmetros ratificados, restore e reconciliação |
| Dataset, janela e orçamento de carga | Operações/QA | benchmark de Wave 5 | baseline e laudos |

Sem parâmetro exigido, a respectiva prova fica BLOCKED. Valores técnicos podem ser propostos pelos agentes com medidas; compromissos de produto e retenção exigem ratificação apropriada. A revisão semântica fixa a política e o critério de decisão, não antecipa esses resultados. Não há autorização para segunda instância, FDW, deploy ou implementação dos módulos futuros.

## CI e limites

Os dois checks de PR que falharam no checkout upstream e o checkout do CLI Release foram alinhados à action já fixada no composite local, preservando ref, histórico e tags. Outros workflows de publicação/infra herdados seguem como itens de inspeção de BR-CIREF/BR-PATH, sem disparar publicação. Confirmar checks no novo SHA; falhas não são dispensadas. A revisão de decisões e hashes é controlada por diff e owner, não por hash como prova de autoridade.

Status desta etapa: revisão semântica autoral completa do catálogo, implementação e provas funcionais pendentes, segunda revisão independente/merge conforme fluxo normal.
