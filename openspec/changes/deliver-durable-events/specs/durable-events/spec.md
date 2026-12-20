# Outbox, PGMQ e workflows

## Purpose

Estabelecer critérios verificáveis para outbox, pgmq e workflows na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: EVT-A Publicação transacional

A plataforma SHALL persistir domínio, auditoria, evento e envio obrigatório elegível em um único commit; intenção futura tem despacho posterior transacional.

#### Scenario: EVT-A Aceite

- **WHEN** a operação termina com sucesso
- **THEN** o harness SQL comprova operação consultável e uma tarefa por destino; 202 HTTP real é prova separada na 2B

#### Scenario: EVT-A Exceção

- **WHEN** o envio à fila falha ou PGMQ é incompatível
- **THEN** nenhuma alteração parcial é confirmada

### Requirement: EVT-B Replay por consumidor

A plataforma SHALL reconciliar deliveries duráveis por destino após desconexão ou commits fora de ordem.

#### Scenario: EVT-B Aceite

- **WHEN** B confirma antes de A e o listener reinicia
- **THEN** ambos os eventos chegam ao assinante autorizado e duplicatas são reconhecidas

#### Scenario: EVT-B Exceção

- **WHEN** um destino está atrasado ou perde autorização
- **THEN** a limpeza preserva pendências válidas e o destino revogado deixa de receber dados

### Requirement: QUE-A Retentativas limitadas

A plataforma SHALL reservar com VT, renovar durante trabalho longo e aplicar backoff limitado e DLQ.

#### Scenario: QUE-A Aceite

- **WHEN** o worker cai depois de um efeito externo
- **THEN** a nova tentativa usa a mesma chave e reconcilia o resultado antes de repetir

#### Scenario: QUE-A Exceção

- **WHEN** o erro é permanente ou esgotou max_attempts
- **THEN** DLQ e diagnóstico ficam registrados antes da remoção da mensagem original

### Requirement: WF-A Integrações assíncronas

A plataforma SHALL correlacionar aceite e conclusão de Activepieces e n8n e programar reconciliação idempotente.

#### Scenario: WF-A Aceite

- **WHEN** um workflow retorna execution_id
- **THEN** a operação continua pendente até callback autenticado ou reconciliação

#### Scenario: WF-A Exceção

- **WHEN** o callback chega duas vezes ou fora de ordem
- **THEN** o estado terminal não regride e há uma única conclusão

### Requirement: BR-QUEUE Exigir PGMQ operacional

A plataforma SHALL cumprir a seguinte regra. Exigir smoke real da versão PGMQ no perfil jobs antes de habilitar producers e consumidores.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D08, D15.

#### Scenario: BR-QUEUE-OK Aceite

- **WHEN** o perfil jobs inicia
- **THEN** verificar versão e executar ida e volta em fila de laboratório

#### Scenario: BR-QUEUE-EX Exceção

- **WHEN** a extensão está ausente
- **THEN** impedir consumo e informar indisponibilidade do perfil

### Requirement: BR-SEND Enfileirar atomicamente

A plataforma SHALL cumprir a seguinte regra. Confirmar domínio, intenção, auditoria, evento, destinos e envio obrigatório elegível em um commit; tarefa futura tem registro durável e despacho posterior transacional.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D01, D08.

#### Scenario: BR-SEND-OK Aceite

- **WHEN** pedido elegível confirma com dois destinos
- **THEN** persistir intenção, auditoria, evento e envio obrigatório para cada destino antes de retornar sucesso do comando SQL

#### Scenario: BR-SEND-EX Exceção

- **WHEN** enqueue obrigatório falha antes do commit
- **THEN** reverter o comando SQL sem sucesso; 2B comprova ausência de 202 HTTP

### Requirement: BR-ENV Versionar envelope mínimo

A plataforma SHALL cumprir a seguinte regra. Envelope mínimo versionado contém event_id, tipo, data, escopo, correlação e referência; consumidor desconhecido coloca em quarentena.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D07, D13.

#### Scenario: BR-ENV-OK Aceite

- **WHEN** o produtor envia mensagem conhecida
- **THEN** validar versão, tenant, tipo, data, correlação e referência

#### Scenario: BR-ENV-EX Exceção

- **WHEN** versão desconhecida chega ao consumidor
- **THEN** quarentenar e impedir chamada externa

### Requirement: BR-FAN Separar destinos independentes

A plataforma SHALL cumprir a seguinte regra. Materializar destinatários obrigatórios elegíveis no momento da publicação; cada destino tem progresso próprio e política de retenção.

Origem `EVT-03` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D07.

#### Scenario: BR-FAN-OK Aceite

- **WHEN** dois destinos estão inscritos e um confirma
- **THEN** registrar ACK apenas para o primeiro

#### Scenario: BR-FAN-EX Exceção

- **WHEN** o segundo destino ainda tem pendência
- **THEN** não limpar o evento por delivered_at global

### Requirement: BR-CURSOR Recuperar commits fora de ordem

A plataforma SHALL cumprir a seguinte regra. Separar UUID do progresso; reconciliar entregas pendentes por destino inclusive commits fora de ordem; cursor versionado expira com ressincronização.

Origem `EVT-01` · requisito `EVT-B` · nível T2.

Decisões ratificadas: D07.

#### Scenario: BR-CURSOR-OK Aceite

- **WHEN** B confirma antes de A no mesmo tópico
- **THEN** o catch-up encontra A e B mesmo com UUID de A menor

#### Scenario: BR-CURSOR-EX Exceção

- **WHEN** o cliente envia cursor numérico do laboratório antigo
- **THEN** aplicar adaptador versionado ou solicitar ressincronização sem conversão implícita

### Requirement: BR-ACK Deduplicar ACK

A plataforma SHALL cumprir a seguinte regra. Confirmar por evento e destino autorizado; duplicata preserva confirmação inicial; cursor só avança sobre posição confirmada, sem excluir pendências.

Origem `EVT-03` · requisito `EVT-B` · nível T2.

Decisões ratificadas: D07, D03.

#### Scenario: BR-ACK-OK Aceite

- **WHEN** mesmo destino autorizado confirma duas vezes
- **THEN** manter uma linha e instante inicial por evento e destino

#### Scenario: BR-ACK-EX Exceção

- **WHEN** ACK pertence a outro destino
- **THEN** recusar e preservar progresso

### Requirement: BR-RECONNECT Retomar canal sem perda permanente

A plataforma SHALL cumprir a seguinte regra. Reassinar e reconciliar pendências duráveis antes de declarar sincronização; limitar buffer por consumidor.

Origem `EVT-02` · requisito `EVT-B` · nível T2.

Decisões ratificadas: D07.

#### Scenario: BR-RECONNECT-OK Aceite

- **WHEN** a conexão LISTEN cai durante publicações
- **THEN** reassinar e consultar pendências persistidas antes de declarar sincronização

#### Scenario: BR-RECONNECT-EX Exceção

- **WHEN** a fila do cliente lento ultrapassa o limite
- **THEN** desconectar com cursor recuperável e preservar os demais clientes

### Requirement: BR-SCOPE Revalidar escopo de realtime

A plataforma SHALL cumprir a seguinte regra. Revalidar o escopo do assinante para replay e ao vivo, cessar entrega revogada e registrar decisão de descarte conforme retenção.

Origem `EVT-02` · requisito `EVT-B` · nível T2.

Decisões ratificadas: D03, D07.

#### Scenario: BR-SCOPE-OK Aceite

- **WHEN** o assinante autorizado recebe replay e eventos ao vivo
- **THEN** filtrar ambos pelo mesmo tenant e tópico

#### Scenario: BR-SCOPE-EX Exceção

- **WHEN** permissão é revogada durante a sessão
- **THEN** cessar entregas do escopo antes do próximo envio

### Requirement: BR-STATE Vincular transições à intenção

A plataforma SHALL cumprir a seguinte regra. Separar intenção e transporte; transições de intenção usam versão, tentativa e resultado confirmado; cancelado sem efeito é terminal.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D09.

#### Scenario: BR-STATE-OK Aceite

- **WHEN** um pedido ready é reservado
- **THEN** mudar para in_progress e vincular uma tentativa ao pedido

#### Scenario: BR-STATE-EX Exceção

- **WHEN** pedido cancelado ainda aparece no transporte
- **THEN** confirmar descarte sem executar o efeito

### Requirement: BR-PRIO Separar prioridade e agenda

A plataforma SHALL cumprir a seguinte regra. Despachante único seleciona elegíveis por not_before, prioridade e desempate estável, com limite de espera definido; PGMQ transporta a decisão.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08.

#### Scenario: BR-PRIO-OK Aceite

- **WHEN** dois pedidos elegíveis ainda dentro do limite de idade
- **THEN** selecionar menor request_priority e desempatar por requested_at e ID

#### Scenario: BR-PRIO-EX Exceção

- **WHEN** pedido mais prioritário tem not_before futuro
- **THEN** não enviar antes da elegibilidade e despachar o elegível

### Requirement: BR-LEASE Renovar reserva

A plataforma SHALL cumprir a seguinte regra. Cada reserva tem tentativa e versão de posse; renovar antes da expiração; confirmação exige posse atual e reconciliação se expirada.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D09.

#### Scenario: BR-LEASE-OK Aceite

- **WHEN** um job longo permanece ativo
- **THEN** renovar VT antes de expirar enquanto a reserva pertence ao worker

#### Scenario: BR-LEASE-EX Exceção

- **WHEN** o worker perdeu a reserva
- **THEN** interromper novas ações e reconciliar antes de confirmar

### Requirement: BR-RETRY Limitar retentativas

A plataforma SHALL cumprir a seguinte regra. Contabilizar cada tentativa iniciada uma vez, aplicar backoff limitado e jitter a falha transitória confirmada; desconhecida segue reconciliação.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D09.

#### Scenario: BR-RETRY-OK Aceite

- **WHEN** falha transitória comprovada abaixo de max_attempts
- **THEN** sortear atraso entre zero e min(teto, base vezes 2 elevado a tentativa menos um) e persistir próxima elegibilidade

#### Scenario: BR-RETRY-EX Exceção

- **WHEN** resultado desconhecido ou erro definitivo
- **THEN** reconciliar desconhecido, encaminhar definitivo à DLQ

### Requirement: BR-DLQ Preservar diagnóstico

A plataforma SHALL cumprir a seguinte regra. Persistir diagnóstico minimizado, tentativa, intenção e destino antes de arquivar transporte; DLQ não implica falha definitiva se efeito desconhecido.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D09.

#### Scenario: BR-DLQ-OK Aceite

- **WHEN** falha definitiva confirmada ou tentativas elegíveis esgotadas
- **THEN** persistir DLQ e vínculo antes de arquivar original, estado de negócio conforme resultado

#### Scenario: BR-DLQ-EX Exceção

- **WHEN** registro DLQ falha
- **THEN** manter mensagem recuperável sem ACK de sucesso

### Requirement: BR-REDRIVE Governar reprocessamento

A plataforma SHALL cumprir a seguinte regra. Reprocessamento autorizado cria geração e tentativa próprias, preservando identidade do efeito original; bloquear paralelismo e repetição de efeito já confirmado.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D06, D09.

#### Scenario: BR-REDRIVE-OK Aceite

- **WHEN** operador autorizado reprocessa falha comprovada e sem tentativa ativa
- **THEN** registrar geração, causa e chave original do efeito

#### Scenario: BR-REDRIVE-EX Exceção

- **WHEN** efeito já confirmado ou intenção ativa
- **THEN** recusar duplicação e encaminhar revisão se resultado incerto

### Requirement: BR-EFFECT Reconciliar efeito incerto

A plataforma SHALL cumprir a seguinte regra. Classificar resultado como sucesso, falha transitória, definitiva ou desconhecido; reconciliar desconhecido por chave antes de decidir retry ou revisão.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D09, D06.

#### Scenario: BR-EFFECT-OK Aceite

- **WHEN** o provedor executou e o worker caiu antes do ACK
- **THEN** consultar resultado por chave antes de nova tentativa

#### Scenario: BR-EFFECT-EX Exceção

- **WHEN** o provider não permite confirmar o resultado
- **THEN** suspender repetição automática para revisão

### Requirement: BR-EXTERNAL Separar aceite de conclusão

A plataforma SHALL cumprir a seguinte regra. Persistir correlação e aceite de workflow sem concluir intenção; timeout e retorno sem execution_id seguem reconciliação.

Origem `WF-01` · requisito `WF-A` · nível T2.

Decisões ratificadas: D09.

#### Scenario: BR-EXTERNAL-OK Aceite

- **WHEN** workflow aceita e retorna execution_id
- **THEN** persistir espera, prazo e correlação antes de liberar transporte

#### Scenario: BR-EXTERNAL-EX Exceção

- **WHEN** HTTP 202 sem execution_id ou sem confirmação de conclusão
- **THEN** manter operação pendente e conciliar, não marcar sucesso

### Requirement: BR-CALLBACK Aplicar callback terminal uma vez

A plataforma SHALL cumprir a seguinte regra. Associar callback autenticado à intenção, execução e geração atuais; conclusão terminal única; duplicatas e eventos tardios preservam estado.

Origem `WF-01` · requisito `WF-A` · nível T2.

Decisões ratificadas: D09, D03.

#### Scenario: BR-CALLBACK-OK Aceite

- **WHEN** o callback autenticado corresponde à execução ativa
- **THEN** persistir resultado e emitir um evento terminal

#### Scenario: BR-CALLBACK-EX Exceção

- **WHEN** callback antigo, duplicado ou sem autenticação chega
- **THEN** preservar estado e registrar categoria do descarte

### Requirement: BR-CRON Conciliar trabalhos vencidos

A plataforma SHALL cumprir a seguinte regra. Registrar agendamento único por banco e chave, destino, janela, orçamento e política de sobreposição; reconciliar atrasos e falhas.

Origem `QUE-04` · requisito `WF-A` · nível T2.

Decisões ratificadas: D08.

#### Scenario: BR-CRON-OK Aceite

- **WHEN** scheduler central em postgres registra a mesma tarefa duas vezes
- **THEN** manter um agendamento por banco e chave com destino explícito

#### Scenario: BR-CRON-EX Exceção

- **WHEN** a execução anterior ainda está ativa
- **THEN** evitar sobreposição e medir atraso e idade da pendência

### Requirement: BR-CANCEL Tratar cancelamento durante execução

A plataforma SHALL cumprir a seguinte regra. Cancelar antes de efeito confirmado e sem trabalho em curso; durante efeito incerto registrar pedido de cancelamento e reconciliar sem declarar cancelado prematuramente.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D09.

#### Scenario: BR-CANCEL-OK Aceite

- **WHEN** worker recebe cancelamento enquanto efeito ainda não começou
- **THEN** confirmar cancelamento sem executar ação

#### Scenario: BR-CANCEL-EX Exceção

- **WHEN** efeito já confirmado ou resultado desconhecido
- **THEN** preservar sucesso confirmado ou encaminhar reconciliação sem alegar cancelamento

### Requirement: BR-METRICS Monitorar backlog por destino

A plataforma SHALL cumprir a seguinte regra. Medir backlog por destino e classe, idade elegível, tentativas, expiradas, DLQ e reconciliações; alertar segundo orçamento.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D15, D09.

#### Scenario: BR-METRICS-OK Aceite

- **WHEN** a fila acumula mensagens visíveis, reservadas e adiadas
- **THEN** relatar contagem por classe, idade da mais antiga elegível, retries e DLQ

#### Scenario: BR-METRICS-EX Exceção

- **WHEN** um destino supera o prazo acordado
- **THEN** emitir alerta com fila e responsável sem payload bruto
### Requirement: BR-SCHEDULE Despachar intenção futura

A plataforma SHALL cumprir a seguinte regra. Intenção futura persiste sem reserva prematura; despachante serializa seleção e envio no mesmo commit com registro único de geração e destino.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D08.

#### Scenario: BR-SCHEDULE-OK Aceite

- **WHEN** not_before chega e dois despachantes concorrem
- **THEN** um envio confirmado por intenção e destino

#### Scenario: BR-SCHEDULE-EX Exceção

- **WHEN** enqueue falha
- **THEN** intenção continua elegível sem duplicata nem confirmação

### Requirement: BR-DESTREG Registrar destinatários e progresso

A plataforma SHALL cumprir a seguinte regra. Registro de inscrições é versionado; publicação captura destinos obrigatórios; novas inscrições têm regra explícita de início e revogação preserva decisão histórica.

Origem `EVT-03` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D07.

#### Scenario: BR-DESTREG-OK Aceite

- **WHEN** evento tem dois destinos e só um confirma
- **THEN** manter pendência do outro

#### Scenario: BR-DESTREG-EX Exceção

- **WHEN** destino novo não possui política de replay
- **THEN** não atribuir histórico automaticamente

### Requirement: BR-RESYNC Ressincronizar cursor expirado

A plataforma SHALL cumprir a seguinte regra. Cursor expirado sinaliza necessidade de snapshot autorizado e checkpoint consistente, depois replay e dedupe; cliente não recebe sucesso silencioso.

Origem `EVT-01` · requisito `EVT-B` · nível T2.

Decisões ratificadas: D07, D13.

#### Scenario: BR-RESYNC-OK Aceite

- **WHEN** cliente reconecta depois da retenção
- **THEN** recebe indicação de resync e pode obter snapshot e checkpoint

#### Scenario: BR-RESYNC-EX Exceção

- **WHEN** snapshot falha antes de completar
- **THEN** não emitir cursor de conclusão

### Requirement: BR-EVVERSION Evoluir envelope de evento

A plataforma SHALL cumprir a seguinte regra. Versionar schemas e manter adaptadores explícitos para versões suportadas; versões desconhecidas seguem quarentena sem efeito.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

Decisões ratificadas: D07, D13.

#### Scenario: BR-EVVERSION-OK Aceite

- **WHEN** consumidor suporta v1 e v2 declaradas
- **THEN** validar e processar ambos mantendo identidade

#### Scenario: BR-EVVERSION-EX Exceção

- **WHEN** versão não suportada
- **THEN** registrar incompatibilidade sem confirmar sucesso de negócio

### Requirement: BR-ATTEMPT Rejeitar confirmação tardia

A plataforma SHALL cumprir a seguinte regra. Vincular tentativa a posse e versão; perda de reserva impede confirmar transição por tentativa anterior, resultado externo tardio segue reconciliação.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D09.

#### Scenario: BR-ATTEMPT-OK Aceite

- **WHEN** reserva expira e novo worker assume
- **THEN** somente tentativa atual decide estado após reconciliação

#### Scenario: BR-ATTEMPT-EX Exceção

- **WHEN** worker anterior confirma tarde
- **THEN** preservar estado atual e registrar resultado para reconciliação

### Requirement: BR-FAIRNESS Evitar espera indefinida

A plataforma SHALL cumprir a seguinte regra. Perfil define limite de idade da intenção elegível; ao exceder, selecionar pelo critério de envelhecimento aprovado e registrar indicador.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D15.

#### Scenario: BR-FAIRNESS-OK Aceite

- **WHEN** chegam continuamente tarefas de prioridade alta
- **THEN** tarefa antiga é selecionada dentro do limite sob carga prevista

#### Scenario: BR-FAIRNESS-EX Exceção

- **WHEN** capacidade insuficiente para limite
- **THEN** alertar e bloquear aceite de carga

### Requirement: BR-TRANSITIONS Definir transições de intenção

A plataforma SHALL cumprir a seguinte regra. Estados preservam queued, ready, in_progress, blocked e terminais; retry_wait, waiting_external e reconciling são explicitamente versionados; transporte tem status separado.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D08, D09.

#### Scenario: BR-TRANSITIONS-OK Aceite

- **WHEN** intenção passa ready, in_progress, waiting_external e succeeded com confirmação
- **THEN** registrar transições únicas e evidência

#### Scenario: BR-TRANSITIONS-EX Exceção

- **WHEN** tentativa tenta regredir succeeded para ready
- **THEN** rejeitar sem alterar resultado

### Requirement: BR-WFWAIT Conciliar timeout externo

A plataforma SHALL cumprir a seguinte regra. Aceite sem conclusão entra waiting_external com prazo, referência e próxima reconciliação; ausência de confirmação ao prazo vira reconciling.

Origem `WF-01` · requisito `WF-A` · nível T2.

Decisões ratificadas: D09.

#### Scenario: BR-WFWAIT-OK Aceite

- **WHEN** callback não chega mas consulta confirma sucesso
- **THEN** persistir conclusão única

#### Scenario: BR-WFWAIT-EX Exceção

- **WHEN** consulta não permite afirmar resultado
- **THEN** manter reconciling e encaminhar revisão sem repetição automática

### Requirement: BR-CANCELRACE Conciliar cancelamento e efeito

A plataforma SHALL cumprir a seguinte regra. Cancelamento antes do efeito termina cancelado; durante efeito em andamento é pedido pendente; efeito confirmado mantém resultado e eventual compensação é nova decisão.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

Decisões ratificadas: D09.

#### Scenario: BR-CANCELRACE-OK Aceite

- **WHEN** cancelamento chega antes da execução e posse é válida
- **THEN** encerrar cancelado e arquivar transporte

#### Scenario: BR-CANCELRACE-EX Exceção

- **WHEN** efeito foi confirmado antes da solicitação
- **THEN** preservar sucesso e registrar cancelamento não aplicável
