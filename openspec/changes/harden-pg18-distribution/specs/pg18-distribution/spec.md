# Distribuição PG18 e orçamento de recursos

## Purpose

Estabelecer critérios verificáveis para distribuição pg18 e orçamento de recursos na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DIST-A Release verificável

A plataforma SHALL produzir builds fixados por origem e declarar versões reais das extensões.

#### Scenario: DIST-A Aceite

- **WHEN** build limpo da minor escolhida termina
- **THEN** slim e full informam versão, hashes, SBOM e resultado da matriz de paridade incluindo UUIDv7 e PGMQ

#### Scenario: DIST-A Exceção

- **WHEN** falta artefato obrigatório ou há mais de uma biblioteca candidata
- **THEN** o build falha com o nome do artefato

### Requirement: DIST-B Perfil Swarm

A plataforma SHALL validar orçamento de RAM, conexões, logs e referência imutável antes da promoção.

#### Scenario: DIST-B Aceite

- **WHEN** o perfil de desenvolvimento inicia sob o limite declarado
- **THEN** healthcheck e carga representativa passam com margem de memória documentada, sem OOM

#### Scenario: DIST-B Exceção

- **WHEN** shared_buffers iguala ou excede o limite ou release usa tag mutável
- **THEN** a validação reprova o perfil

### Requirement: DIST-C CI por impacto

A plataforma SHALL executar verificações conforme caminhos e tornar omissões explícitas.

#### Scenario: DIST-C Aceite

- **WHEN** uma alteração afeta DDL, provas, scripts ou bridge
- **THEN** o workflow inclui testes correspondentes, SHA, versão e logs sanitizados

#### Scenario: DIST-C Exceção

- **WHEN** um passo obrigatório foi omitido
- **THEN** o job de promoção recusa o relatório incompleto

### Requirement: BR-MINOR Atualizar somente a série 18

A plataforma SHALL atualizar somente a série 18.

Origem `DIST-01` · requisito `DIST-A` · nível T2.

#### Scenario: BR-MINOR-OK Aceite

- **WHEN** a minor escolhida passa no volume da RC1 clonado
- **THEN** versão, UUIDv7 e contagens são preservados após upgrade

#### Scenario: BR-MINOR-EX Exceção

- **WHEN** a proposta muda de major
- **THEN** reprovar antes da promoção

### Requirement: BR-PIN Fixar fontes e hashes

A plataforma SHALL fixar fontes e hashes.

Origem `DIST-05` · requisito `DIST-A` · nível T2.

#### Scenario: BR-PIN-OK Aceite

- **WHEN** dois runners limpos usam o mesmo lock
- **THEN** manifestos de origens, patches e licenças coincidem

#### Scenario: BR-PIN-EX Exceção

- **WHEN** uma origem muda sem revisão
- **THEN** interromper a publicação e apontar a divergência

### Requirement: BR-LIB Resolver bibliotecas pela derivação

A plataforma SHALL resolver bibliotecas pela derivação.

Origem `DIST-04` · requisito `DIST-A` · nível T2.

#### Scenario: BR-LIB-OK Aceite

- **WHEN** um plugin possui caminho único no pacote
- **THEN** a imagem carrega a biblioteca da derivação esperada

#### Scenario: BR-LIB-EX Exceção

- **WHEN** dois caminhos competem pelo mesmo nome
- **THEN** falhar sem escolher o primeiro resultado

### Requirement: BR-EXT Classificar cada extensão por perfil

A plataforma SHALL classificar cada extensão por perfil.

Origem `DIST-04` · requisito `DIST-A` · nível T2.

#### Scenario: BR-EXT-OK Aceite

- **WHEN** o perfil jobs requer PGMQ
- **THEN** registrar versão, schema, preload e resultado de send/read/archive

#### Scenario: BR-EXT-EX Exceção

- **WHEN** apenas o arquivo control está disponível
- **THEN** marcar a capacidade indisponível e impedir ativação de jobs

### Requirement: BR-RAM Orçar memória por perfil

A plataforma SHALL orçar memória por perfil.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

#### Scenario: BR-RAM-OK Aceite

- **WHEN** a carga de referência usa o pool e paralelismo configurados
- **THEN** pico medido fica abaixo do limite e preserva a margem declarada

#### Scenario: BR-RAM-EX Exceção

- **WHEN** o perfil combina 3 GB de buffers e limite de 2560M
- **THEN** rejeitar antes de iniciar o serviço

### Requirement: BR-POOL Reservar conexões administrativas

A plataforma SHALL reservar conexões administrativas.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

#### Scenario: BR-POOL-OK Aceite

- **WHEN** as réplicas atingem simultaneamente o máximo dos pools
- **THEN** a soma com manutenção e listeners respeita o teto reservado

#### Scenario: BR-POOL-EX Exceção

- **WHEN** PgBouncer usa pooling transacional para LISTEN persistente
- **THEN** exigir conexão dedicada antes da homologação

### Requirement: BR-IMG Promover por digest

A plataforma SHALL promover por digest.

Origem `DIST-03` · requisito `DIST-B` · nível T2.

#### Scenario: BR-IMG-OK Aceite

- **WHEN** o digest testado coincide com o do stack
- **THEN** registrar arquitetura e digest anterior para retorno

#### Scenario: BR-IMG-EX Exceção

- **WHEN** o stack de release traz só tag mutável
- **THEN** impedir promoção

### Requirement: BR-LOG Preservar diagnóstico sanitizado

A plataforma SHALL preservar diagnóstico sanitizado.

Origem `DIST-06` · requisito `DIST-B` · nível T2.

#### Scenario: BR-LOG-OK Aceite

- **WHEN** uma consulta lenta gera erro controlado
- **THEN** correlacionar duração, SQLSTATE e request_id sem dados pessoais

#### Scenario: BR-LOG-EX Exceção

- **WHEN** o perfil registra apenas fatal
- **THEN** reprovar o teste de observabilidade

### Requirement: BR-PATH Disparar CI por impacto

A plataforma SHALL disparar CI por impacto.

Origem `DIST-07` · requisito `DIST-C` · nível T0.

#### Scenario: BR-PATH-OK Aceite

- **WHEN** um PR altera apenas database/ddl
- **THEN** selecionar teste de instalação e regressão de domínio

#### Scenario: BR-PATH-EX Exceção

- **WHEN** um caminho novo não tem cobertura declarada
- **THEN** solicitar classificação antes do aceite

### Requirement: BR-SKIP Distinguir omissão de sucesso

A plataforma SHALL distinguir omissão de sucesso.

Origem `DIST-09` · requisito `DIST-C` · nível T0.

#### Scenario: BR-SKIP-OK Aceite

- **WHEN** todos os checks obrigatórios estão presentes no SHA atual
- **THEN** emitir resumo por etapa e perfil

#### Scenario: BR-SKIP-EX Exceção

- **WHEN** um gate obrigatório foi pulado ou pertence a outro SHA
- **THEN** bloquear promoção com o nome da etapa

### Requirement: BR-VACUUM Controlar churn de filas e tabelas

A plataforma SHALL controlar churn de filas e tabelas.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

#### Scenario: BR-VACUUM-OK Aceite

- **WHEN** o ensaio aplica ciclos de escrita, archive e remoção
- **THEN** medir tuplas mortas, duração de vacuum e ocupação por tabela contra limites do perfil

#### Scenario: BR-VACUUM-EX Exceção

- **WHEN** há crescimento sustentado acima do orçamento
- **THEN** bloquear promoção e registrar ajuste específico para a tabela

### Requirement: BR-WAL Dimensionar checkpoints e WAL

A plataforma SHALL dimensionar checkpoints e WAL.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

#### Scenario: BR-WAL-OK Aceite

- **WHEN** a carga simula pico e retorno ao estado estável
- **THEN** registrar bytes WAL, frequência de checkpoints e espaço livre após retenção

#### Scenario: BR-WAL-EX Exceção

- **WHEN** a reserva de disco é consumida
- **THEN** emitir alerta e interromper o ensaio antes do esgotamento
