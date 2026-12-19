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

A plataforma SHALL recuperar até ponto conhecido.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

#### Scenario: BR-RESTORE-OK Aceite

- **WHEN** um alvo PITR separa dois marcadores sintéticos
- **THEN** apenas o primeiro existe e os tempos atendem RPO e RTO definidos no perfil

#### Scenario: BR-RESTORE-EX Exceção

- **WHEN** falta segmento de WAL
- **THEN** falhar isoladamente sem afetar origem

### Requirement: BR-ROLLBACK Verificar retorno de versão

A plataforma SHALL verificar retorno de versão.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

#### Scenario: BR-ROLLBACK-OK Aceite

- **WHEN** uma atualização precisa ser revertida
- **THEN** testar digest anterior em cópia compatível com contagens e jobs reconciliados

#### Scenario: BR-ROLLBACK-EX Exceção

- **WHEN** a estrutura persistida é incompatível
- **THEN** impedir troca direta e usar restauração previamente ensaiada

### Requirement: BR-LOAD Medir capacidade com orçamento prévio

A plataforma SHALL medir capacidade com orçamento prévio.

Origem `DIST-10` · requisito `OPS-B` · nível T2.

#### Scenario: BR-LOAD-OK Aceite

- **WHEN** o mesmo dataset passa por API e workers
- **THEN** registrar P50, P95, P99, throughput, locks, WAL, pool, autovacuum e atraso de fila

#### Scenario: BR-LOAD-EX Exceção

- **WHEN** o limite de uma métrica obrigatória é excedido ou não existe
- **THEN** reter aceite com métrica e responsável

### Requirement: BR-AIO Avaliar I/O do PG18

A plataforma SHALL avaliar I/O do PG18.

Origem `DIST-10` · requisito `OPS-B` · nível T2.

#### Scenario: BR-AIO-OK Aceite

- **WHEN** a carga executa leitura e manutenção em perfis de AIO compatíveis
- **THEN** registrar io_method, io_workers, pg_stat_io e comparação sob mesmo disco

#### Scenario: BR-AIO-EX Exceção

- **WHEN** o runner não suporta o método proposto
- **THEN** registrar limitação sem extrapolar resultados

### Requirement: BR-HANDOFF Validar entrega a outro agente

A plataforma SHALL validar entrega a outro agente.

Origem `AI-01` · requisito `OPS-B` · nível T2.

#### Scenario: BR-HANDOFF-OK Aceite

- **WHEN** um agente novo executa a referência sem histórico do chat
- **THEN** registrar tempo até lab, mock e primeira chamada SDK e associar evidências à revisão

#### Scenario: BR-HANDOFF-EX Exceção

- **WHEN** a execução depende de passo não documentado
- **THEN** abrir pendência no guia e repetir em clone limpo

### Requirement: BR-BACKUP Testar cadeia de backups

A plataforma SHALL testar cadeia de backups.

Origem `DIST-10` · requisito `OPS-A` · nível T2.

#### Scenario: BR-BACKUP-OK Aceite

- **WHEN** um perfil usa cópia integral e incrementais encadeados
- **THEN** reconstituir em destino vazio e conferir manifesto e dados antes de abrir o serviço

#### Scenario: BR-BACKUP-EX Exceção

- **WHEN** um elo ou checksum está ausente
- **THEN** invalidar a cadeia e preservar a última cópia íntegra
