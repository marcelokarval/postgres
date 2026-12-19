# Recuperação, capacidade e aceite integrado

## Purpose

Estabelecer critérios verificáveis para recuperação, capacidade e aceite integrado na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: OPS-A Recuperação verificável

A plataforma SHALL restaurar um backup e recuperar até ponto conhecido em ambiente descartável.

#### Scenario: OPS-A Aceite

- **WHEN** há marcadores sintéticos antes e depois do alvo PITR
- **THEN** o primeiro marcador está presente, o segundo ausente e RPO/RTO medidos atendem objetivos previamente escritos

#### Scenario: OPS-A Exceção

- **WHEN** um segmento requerido não está disponível
- **THEN** a prova falha sem modificar o cluster de origem

### Requirement: OPS-B Aceite de release

A plataforma SHALL vincular laudos a SHA, digest, perfil e orçamento de desempenho aprovado antes do teste.

#### Scenario: OPS-B Aceite

- **WHEN** API, SDK e worker processam o lote de referência
- **THEN** P50/P95/P99, throughput, RAM, WAL, locks, autovacuum, pool e atraso de fila ficam registrados e comparados ao orçamento

#### Scenario: OPS-B Exceção

- **WHEN** falta teste obrigatório ou uma métrica excede o limite
- **THEN** a promoção permanece bloqueada com responsável e motivo

### Requirement: BR-RESTORE Recuperar até ponto conhecido

A plataforma SHALL cumprir a seguinte regra. Ensaiar PITR em destino isolado, validar marcadores e medir RPO pelo dado recuperado e RTO pelo tempo até serviço validado contra metas aprovadas.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

Decisões ratificadas: D16.

#### Scenario: BR-RESTORE-OK Aceite

- **WHEN** um alvo PITR separa dois marcadores sintéticos
- **THEN** apenas o primeiro existe e os tempos atendem RPO e RTO definidos no perfil

#### Scenario: BR-RESTORE-EX Exceção

- **WHEN** falta segmento de WAL
- **THEN** falhar isoladamente sem afetar origem

### Requirement: BR-ROLLBACK Verificar retorno de versão

A plataforma SHALL cumprir a seguinte regra. Restaurar digest e estado compatíveis em cópia; reconciliar intenções e efeitos externos após retorno antes de liberar processamento.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

Decisões ratificadas: D16, D09.

#### Scenario: BR-ROLLBACK-OK Aceite

- **WHEN** atualização requer retorno e cópia compatível está disponível
- **THEN** ensaiar restauração e reconciliar efeitos externos antes de reativar jobs

#### Scenario: BR-ROLLBACK-EX Exceção

- **WHEN** estrutura não é compatível ou efeito não confirmado
- **THEN** bloquear troca direta e manter processamento suspenso até recuperação aprovada

### Requirement: BR-LOAD Medir capacidade com orçamento prévio

A plataforma SHALL cumprir a seguinte regra. Fixar dataset, carga, janela, ambiente e orçamento antes do teste; medir API, filas, memória, WAL, locks e percentis, bloquear falta ou excesso.

Origem `DIST-10` · requisito `OPS-B` · nível T2.

Decisões ratificadas: D15, D16.

#### Scenario: BR-LOAD-OK Aceite

- **WHEN** o mesmo dataset passa por API e workers
- **THEN** registrar P50, P95, P99, throughput, locks, WAL, pool, autovacuum e atraso de fila

#### Scenario: BR-LOAD-EX Exceção

- **WHEN** o limite de uma métrica obrigatória é excedido ou não existe
- **THEN** reter aceite com métrica e responsável

### Requirement: BR-AIO Avaliar I/O do PG18

A plataforma SHALL cumprir a seguinte regra. Comparar métodos AIO suportados em mesmo disco e carga, registrar configuração e pg_stat_io; limitação de runner não prova equivalência.

Origem `DIST-10` · requisito `OPS-B` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-AIO-OK Aceite

- **WHEN** a carga executa leitura e manutenção em perfis de AIO compatíveis
- **THEN** registrar io_method, io_workers, pg_stat_io e comparação sob mesmo disco

#### Scenario: BR-AIO-EX Exceção

- **WHEN** o runner não suporta o método proposto
- **THEN** registrar limitação sem extrapolar resultados

### Requirement: BR-HANDOFF Validar entrega a outro agente

A plataforma SHALL cumprir a seguinte regra. Agente novo reproduz laboratório, mock e SDK em clone limpo sem contexto do chat, com tempos e evidências.

Origem `AI-01` · requisito `OPS-B` · nível T2.

Decisões ratificadas: D17.

#### Scenario: BR-HANDOFF-OK Aceite

- **WHEN** um agente novo executa a referência sem histórico do chat
- **THEN** registrar tempo até lab, mock e primeira chamada SDK e associar evidências à revisão

#### Scenario: BR-HANDOFF-EX Exceção

- **WHEN** a execução depende de passo não documentado
- **THEN** abrir pendência no guia e repetir em clone limpo

### Requirement: BR-BACKUP Testar cadeia de backups

A plataforma SHALL cumprir a seguinte regra. Validar cadeia integral/incremental e checksums em restauração isolada antes da abertura de serviço; elo ausente invalida cadeia.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

Decisões ratificadas: D16.

#### Scenario: BR-BACKUP-OK Aceite

- **WHEN** um perfil usa cópia integral e incrementais encadeados
- **THEN** reconstituir em destino vazio e conferir manifesto e dados antes de abrir o serviço

#### Scenario: BR-BACKUP-EX Exceção

- **WHEN** um elo ou checksum está ausente
- **THEN** invalidar a cadeia e preservar a última cópia íntegra
### Requirement: BR-RECOVERYEFFECT Reconciliar efeitos depois de restore

A plataforma SHALL cumprir a seguinte regra. Após recuperar ponto anterior, manter processamento suspenso até reconciliar operações e efeitos externos já confirmados usando referências duráveis e registros autorizados.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

Decisões ratificadas: D16, D09.

#### Scenario: BR-RECOVERYEFFECT-OK Aceite

- **WHEN** backup anterior ao efeito externo é restaurado
- **THEN** reconciliar efeito e concluir intenção sem repetição

#### Scenario: BR-RECOVERYEFFECT-EX Exceção

- **WHEN** provider não permite confirmação
- **THEN** manter operação bloqueada para revisão
