# Outbox, PGMQ e workflows

## Purpose

Estabelecer critérios verificáveis para outbox, pgmq e workflows na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: EVT-A Publicação transacional

A plataforma SHALL persistir domínio, auditoria, evento e mensagem obrigatória em um único commit.

#### Scenario: EVT-A Aceite

- **WHEN** a operação termina com sucesso
- **THEN** o 202 referencia uma operação consultável e apenas uma tarefa por destino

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

A plataforma SHALL exigir PGMQ operacional.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

#### Scenario: BR-QUEUE-OK Aceite

- **WHEN** o perfil jobs inicia
- **THEN** verificar versão e executar ida e volta em fila de laboratório

#### Scenario: BR-QUEUE-EX Exceção

- **WHEN** a extensão está ausente
- **THEN** impedir consumo e informar indisponibilidade do perfil

### Requirement: BR-SEND Enfileirar atomicamente

A plataforma SHALL enfileirar atomicamente.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

#### Scenario: BR-SEND-OK Aceite

- **WHEN** o pedido válido confirma
- **THEN** persistir intenção, auditoria, evento e envio com mesmo event_id

#### Scenario: BR-SEND-EX Exceção

- **WHEN** o enqueue falha
- **THEN** reverter o comando e não devolver 202

### Requirement: BR-ENV Versionar envelope mínimo

A plataforma SHALL versionar envelope mínimo.

Origem `QUE-01` · requisito `EVT-A` · nível T2.

#### Scenario: BR-ENV-OK Aceite

- **WHEN** o produtor envia mensagem conhecida
- **THEN** validar versão, tenant, tipo, data, correlação e referência

#### Scenario: BR-ENV-EX Exceção

- **WHEN** versão desconhecida chega ao consumidor
- **THEN** quarentenar e impedir chamada externa

### Requirement: BR-FAN Separar destinos independentes

A plataforma SHALL separar destinos independentes.

Origem `EVT-03` · requisito `EVT-A` · nível T2.

#### Scenario: BR-FAN-OK Aceite

- **WHEN** dois destinos estão inscritos e um confirma
- **THEN** registrar ACK apenas para o primeiro

#### Scenario: BR-FAN-EX Exceção

- **WHEN** o segundo destino ainda tem pendência
- **THEN** não limpar o evento por delivered_at global

### Requirement: BR-CURSOR Recuperar commits fora de ordem

A plataforma SHALL recuperar commits fora de ordem.

Origem `EVT-01` · requisito `EVT-B` · nível T2.

#### Scenario: BR-CURSOR-OK Aceite

- **WHEN** B confirma antes de A no mesmo tópico
- **THEN** o catch-up encontra A e B mesmo com UUID de A menor

#### Scenario: BR-CURSOR-EX Exceção

- **WHEN** o cliente envia cursor numérico do laboratório antigo
- **THEN** aplicar adaptador versionado ou solicitar ressincronização sem conversão implícita

### Requirement: BR-ACK Deduplicar ACK

A plataforma SHALL deduplicar ACK.

Origem `EVT-03` · requisito `EVT-B` · nível T2.

#### Scenario: BR-ACK-OK Aceite

- **WHEN** mesmo consumidor confirma duas vezes
- **THEN** manter uma linha por evento e consumidor

#### Scenario: BR-ACK-EX Exceção

- **WHEN** o ACK pertence a outro destino
- **THEN** recusar sem avançar o cursor

### Requirement: BR-RECONNECT Retomar canal sem perda permanente

A plataforma SHALL retomar canal sem perda permanente.

Origem `EVT-02` · requisito `EVT-B` · nível T2.

#### Scenario: BR-RECONNECT-OK Aceite

- **WHEN** a conexão LISTEN cai durante publicações
- **THEN** reassinar e consultar pendências persistidas antes de declarar sincronização

#### Scenario: BR-RECONNECT-EX Exceção

- **WHEN** a fila do cliente lento ultrapassa o limite
- **THEN** desconectar com cursor recuperável e preservar os demais clientes

### Requirement: BR-SCOPE Revalidar escopo de realtime

A plataforma SHALL revalidar escopo de realtime.

Origem `EVT-02` · requisito `EVT-B` · nível T2.

#### Scenario: BR-SCOPE-OK Aceite

- **WHEN** o assinante autorizado recebe replay e eventos ao vivo
- **THEN** filtrar ambos pelo mesmo tenant e tópico

#### Scenario: BR-SCOPE-EX Exceção

- **WHEN** permissão é revogada durante a sessão
- **THEN** cessar entregas do escopo antes do próximo envio

### Requirement: BR-STATE Vincular transições à intenção

A plataforma SHALL vincular transições à intenção.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

#### Scenario: BR-STATE-OK Aceite

- **WHEN** um pedido ready é reservado
- **THEN** mudar para in_progress e vincular uma tentativa ao pedido

#### Scenario: BR-STATE-EX Exceção

- **WHEN** pedido cancelado ainda aparece no transporte
- **THEN** confirmar descarte sem executar o efeito

### Requirement: BR-PRIO Separar prioridade e agenda

A plataforma SHALL separar prioridade e agenda.

Origem `QUE-03` · requisito `QUE-A` · nível T2.

#### Scenario: BR-PRIO-OK Aceite

- **WHEN** dois pedidos elegíveis aguardam despacho
- **THEN** priorizar menor request_priority e desempatar por requested_at e ID

#### Scenario: BR-PRIO-EX Exceção

- **WHEN** o pedido mais prioritário tem not_before futuro
- **THEN** manter agendado e despachar o elegível

### Requirement: BR-LEASE Renovar reserva

A plataforma SHALL renovar reserva.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-LEASE-OK Aceite

- **WHEN** um job longo permanece ativo
- **THEN** renovar VT antes de expirar enquanto a reserva pertence ao worker

#### Scenario: BR-LEASE-EX Exceção

- **WHEN** o worker perdeu a reserva
- **THEN** interromper novas ações e reconciliar antes de confirmar

### Requirement: BR-RETRY Limitar retentativas

A plataforma SHALL limitar retentativas.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-RETRY-OK Aceite

- **WHEN** uma falha transitória ocorre abaixo de max_attempts
- **THEN** sortear atraso entre zero e min(teto, base vezes 2 elevado a tentativa menos um) e registrar próxima elegibilidade

#### Scenario: BR-RETRY-EX Exceção

- **WHEN** a resposta indica erro definitivo
- **THEN** encaminhar diretamente à DLQ

### Requirement: BR-DLQ Preservar diagnóstico

A plataforma SHALL preservar diagnóstico.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-DLQ-OK Aceite

- **WHEN** a tentativa final falha
- **THEN** registrar DLQ, motivo sanitizado e vínculo antes de arquivar original

#### Scenario: BR-DLQ-EX Exceção

- **WHEN** a gravação na DLQ falha
- **THEN** manter original recuperável sem ACK de sucesso

### Requirement: BR-REDRIVE Governar reprocessamento

A plataforma SHALL governar reprocessamento.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-REDRIVE-OK Aceite

- **WHEN** operador autorizado pede nova execução
- **THEN** registrar geração, causa e chave do efeito original

#### Scenario: BR-REDRIVE-EX Exceção

- **WHEN** há execução ativa da mesma intenção
- **THEN** recusar execução paralela duplicada

### Requirement: BR-EFFECT Reconciliar efeito incerto

A plataforma SHALL reconciliar efeito incerto.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-EFFECT-OK Aceite

- **WHEN** o provedor executou e o worker caiu antes do ACK
- **THEN** consultar resultado por chave antes de nova tentativa

#### Scenario: BR-EFFECT-EX Exceção

- **WHEN** o provider não permite confirmar o resultado
- **THEN** suspender repetição automática para revisão

### Requirement: BR-EXTERNAL Separar aceite de conclusão

A plataforma SHALL separar aceite de conclusão.

Origem `WF-01` · requisito `WF-A` · nível T2.

#### Scenario: BR-EXTERNAL-OK Aceite

- **WHEN** Activepieces ou n8n aceita a chamada e retorna execution_id
- **THEN** registrar pendência correlacionada e liberar transporte após persistência

#### Scenario: BR-EXTERNAL-EX Exceção

- **WHEN** apenas o HTTP 202 foi recebido
- **THEN** não marcar o negócio como concluído

### Requirement: BR-CALLBACK Aplicar callback terminal uma vez

A plataforma SHALL aplicar callback terminal uma vez.

Origem `WF-01` · requisito `WF-A` · nível T2.

#### Scenario: BR-CALLBACK-OK Aceite

- **WHEN** o callback autenticado corresponde à execução ativa
- **THEN** persistir resultado e emitir um evento terminal

#### Scenario: BR-CALLBACK-EX Exceção

- **WHEN** callback antigo, duplicado ou sem autenticação chega
- **THEN** preservar estado e registrar categoria do descarte

### Requirement: BR-CRON Conciliar trabalhos vencidos

A plataforma SHALL conciliar trabalhos vencidos.

Origem `QUE-04` · requisito `WF-A` · nível T2.

#### Scenario: BR-CRON-OK Aceite

- **WHEN** scheduler central em postgres registra a mesma tarefa duas vezes
- **THEN** manter um agendamento por banco e chave com destino explícito

#### Scenario: BR-CRON-EX Exceção

- **WHEN** a execução anterior ainda está ativa
- **THEN** evitar sobreposição e medir atraso e idade da pendência

### Requirement: BR-CANCEL Tratar cancelamento durante execução

A plataforma SHALL tratar cancelamento durante execução.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-CANCEL-OK Aceite

- **WHEN** o worker encontra cancelamento antes do efeito externo
- **THEN** confirmar cancelamento sem executar a ação

#### Scenario: BR-CANCEL-EX Exceção

- **WHEN** o efeito já foi confirmado pelo provedor
- **THEN** preservar resultado confirmado e solicitar reconciliação sem alegar cancelamento

### Requirement: BR-METRICS Monitorar backlog por destino

A plataforma SHALL monitorar backlog por destino.

Origem `QUE-02` · requisito `QUE-A` · nível T2.

#### Scenario: BR-METRICS-OK Aceite

- **WHEN** a fila acumula mensagens visíveis, reservadas e adiadas
- **THEN** relatar contagem por classe, idade da mais antiga elegível, retries e DLQ

#### Scenario: BR-METRICS-EX Exceção

- **WHEN** um destino supera o prazo acordado
- **THEN** emitir alerta com fila e responsável sem payload bruto
