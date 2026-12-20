# Distribuição PG18 e orçamento de recursos

## Purpose

Estabelecer critérios verificáveis para distribuição pg18 e orçamento de recursos na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DIST-A Release verificável

A plataforma SHALL produzir builds fixados por origem e declarar versões reais das extensões.

#### Scenario: DIST-A Aceite

- **WHEN** build limpo da minor escolhida termina
- **THEN** slim e full informam versão, hashes, SBOM e matriz por perfil, incluindo UUIDv7 e PGMQ onde obrigatório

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

A plataforma SHALL cumprir a seguinte regra. Atualizar apenas a minor da série 18 após ensaio em cópia RC1, regressões SQL e de extensões, preservando volumes e referências; manter linhas legadas separadas.

Origem `DIST-01` · requisito `DIST-A` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-MINOR-OK Aceite

- **WHEN** a minor da série 18 é instalada em clone RC1
- **THEN** regressões e smoke das extensões passam, versão alvo e registros preservados

#### Scenario: BR-MINOR-EX Exceção

- **WHEN** upgrade de major ou extensão incompatível é proposto
- **THEN** bloquear promoção e registrar incompatibilidade

### Requirement: BR-PIN Fixar fontes e hashes

A plataforma SHALL cumprir a seguinte regra. Fixar versão, hash de fonte, patch, lock, origem e licença de cada dependência; comparar manifestos em dois runners limpos.

Origem `DIST-05` · requisito `DIST-A` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-PIN-OK Aceite

- **WHEN** dois runners limpos usam o mesmo lock
- **THEN** manifestos de origens, patches e licenças coincidem

#### Scenario: BR-PIN-EX Exceção

- **WHEN** uma origem muda sem revisão
- **THEN** interromper a publicação e apontar a divergência

### Requirement: BR-LIB Resolver bibliotecas pela derivação

A plataforma SHALL cumprir a seguinte regra. Resolver cada biblioteca obrigatória por derivação e arquitetura declaradas; ausência ou ambiguidade bloqueia o build.

Origem `DIST-04` · requisito `DIST-A` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-LIB-OK Aceite

- **WHEN** um plugin possui caminho único no pacote
- **THEN** a imagem carrega a biblioteca da derivação esperada

#### Scenario: BR-LIB-EX Exceção

- **WHEN** dois caminhos competem pelo mesmo nome
- **THEN** falhar sem escolher o primeiro resultado

### Requirement: BR-EXT Classificar cada extensão por perfil

A plataforma SHALL cumprir a seguinte regra. Inventariar slim/full por perfil, nome, versão, dependências, preload, disponível, criada e funcional; somente capacidade obrigatória ausente bloqueia o perfil.

Origem `DIST-04` · requisito `DIST-A` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-EXT-OK Aceite

- **WHEN** perfil jobs e variante escolhida terminam as sondas
- **THEN** registrar versão, preload e send/read/archive; perfil base sem PGMQ obrigatório pode ser aceito

#### Scenario: BR-EXT-EX Exceção

- **WHEN** extensão obrigatória só tem arquivo control ou falha no smoke
- **THEN** bloquear perfil dependente, distinguir indisponível de instalada

### Requirement: BR-RAM Orçar memória por perfil

A plataforma SHALL cumprir a seguinte regra. Declarar teto, reserva e orçamento de memória por perfil incluindo paralelismo, work_mem, manutenção e processos auxiliares; exigir ausência de OOM e margem medida.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-RAM-OK Aceite

- **WHEN** a carga de referência usa o pool e paralelismo configurados
- **THEN** pico medido fica abaixo do limite e preserva a margem declarada

#### Scenario: BR-RAM-EX Exceção

- **WHEN** o perfil combina 3 GB de buffers e limite de 2560M
- **THEN** rejeitar antes de iniciar o serviço

### Requirement: BR-POOL Reservar conexões administrativas

A plataforma SHALL cumprir a seguinte regra. Somar pools de todos os processos, workers e conexões dedicadas com reserva administrativa; LISTEN persistente usa sessão dedicada.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15, D07.

#### Scenario: BR-POOL-OK Aceite

- **WHEN** as réplicas atingem simultaneamente o máximo dos pools
- **THEN** a soma com manutenção e listeners respeita o teto reservado

#### Scenario: BR-POOL-EX Exceção

- **WHEN** PgBouncer usa pooling transacional para LISTEN persistente
- **THEN** exigir conexão dedicada antes da homologação

### Requirement: BR-IMG Promover por digest

A plataforma SHALL cumprir a seguinte regra. Promover somente digest e arquitetura testados, mantendo digest anterior e prova de compatibilidade para retorno.

Origem `DIST-03` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15.

#### Scenario: BR-IMG-OK Aceite

- **WHEN** o digest testado coincide com o do stack
- **THEN** registrar arquitetura e digest anterior para retorno

#### Scenario: BR-IMG-EX Exceção

- **WHEN** o stack de release traz só tag mutável
- **THEN** impedir promoção

### Requirement: BR-LOG Preservar diagnóstico sanitizado

A plataforma SHALL cumprir a seguinte regra. Correlacionar erro, duração, restart e request_id quando existente; excluir payload, credenciais e dados pessoais conforme allowlist.

Origem `DIST-06` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15, D16.

#### Scenario: BR-LOG-OK Aceite

- **WHEN** uma consulta lenta gera erro controlado
- **THEN** correlacionar duração, SQLSTATE e request_id sem dados pessoais

#### Scenario: BR-LOG-EX Exceção

- **WHEN** o perfil registra apenas fatal
- **THEN** reprovar o teste de observabilidade

### Requirement: BR-PATH Disparar CI por impacto

A plataforma SHALL cumprir a seguinte regra. Classificar mudanças de DDL, contratos, provas, build, scripts, bridge e documentação; caminho sem classificação bloqueia aceite.

Origem `DIST-07` · requisito `DIST-C` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-PATH-OK Aceite

- **WHEN** um PR altera apenas database/ddl
- **THEN** selecionar teste de instalação e regressão de domínio

#### Scenario: BR-PATH-EX Exceção

- **WHEN** um caminho novo não tem cobertura declarada
- **THEN** solicitar classificação antes do aceite

### Requirement: BR-SKIP Distinguir omissão de sucesso

A plataforma SHALL cumprir a seguinte regra. Registrar resultado de cada check obrigatório por SHA e perfil; SKIPPED e BLOCKED nunca equivalem a PASS.

Origem `DIST-09` · requisito `DIST-C` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-SKIP-OK Aceite

- **WHEN** todos os checks obrigatórios estão presentes no SHA atual
- **THEN** emitir resumo por etapa e perfil

#### Scenario: BR-SKIP-EX Exceção

- **WHEN** um gate obrigatório foi pulado ou pertence a outro SHA
- **THEN** bloquear promoção com o nome da etapa

### Requirement: BR-VACUUM Controlar churn de filas e tabelas

A plataforma SHALL cumprir a seguinte regra. Medir churn, tuplas mortas e ocupação por tabela durante janela e carga fixadas; exceder orçamento bloqueia promoção.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15, D16.

#### Scenario: BR-VACUUM-OK Aceite

- **WHEN** o ensaio aplica ciclos de escrita, archive e remoção
- **THEN** medir tuplas mortas, duração de vacuum e ocupação por tabela contra limites do perfil

#### Scenario: BR-VACUUM-EX Exceção

- **WHEN** há crescimento sustentado acima do orçamento
- **THEN** bloquear promoção e registrar ajuste específico para a tabela

### Requirement: BR-WAL Dimensionar checkpoints e WAL

A plataforma SHALL cumprir a seguinte regra. Medir WAL, checkpoints, retenção e disco livre sob carga declarada; interromper ensaio antes da reserva mínima.

Origem `DIST-02` · requisito `DIST-B` · nível T2.

Decisões ratificadas: D15, D16.

#### Scenario: BR-WAL-OK Aceite

- **WHEN** a carga simula pico e retorno ao estado estável
- **THEN** registrar bytes WAL, frequência de checkpoints e espaço livre após retenção

#### Scenario: BR-WAL-EX Exceção

- **WHEN** a reserva de disco é consumida
- **THEN** emitir alerta e interromper o ensaio antes do esgotamento
### Requirement: BR-PROFILE Declarar catálogo de capacidades por variante e perfil

A plataforma SHALL cumprir a seguinte regra. Cada capacidade tem variante, perfil, versão, estado e prova requerida; jobs exige PGMQ, base pode ser genérica.

Origem `DIST-04` · requisito `DIST-A` · nível T0.

Decisões ratificadas: D15.

#### Scenario: BR-PROFILE-OK Aceite

- **WHEN** um perfil base não exige PGMQ e jobs o exige
- **THEN** base passa seus checks e jobs só passa smoke PGMQ

#### Scenario: BR-PROFILE-EX Exceção

- **WHEN** um plugin tem control mas falta preload obrigatório
- **THEN** marcar a capacidade não operacional e bloquear somente perfil dependente

### Requirement: BR-CIREF Preservar checks herdados do fork

A plataforma SHALL cumprir a seguinte regra. Checks de PR usam checkout disponível e fixado, preservando ref, histórico e tags; falhas de CI ficam rastreáveis.

Origem `DIST-07` · requisito `DIST-C` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-CIREF-OK Aceite

- **WHEN** PR documental dispara os dois checks herdados
- **THEN** checkout chega aos scripts e à validação de versão

#### Scenario: BR-CIREF-EX Exceção

- **WHEN** action herdada não pode ser resolvida
- **THEN** registrar falha de infraestrutura e impedir PASS do check

### Requirement: BR-CISTEPS Expor etapas e diagnóstico da CI

A plataforma SHALL cumprir a seguinte regra. Exibir preparação, cache, build, provas e evidências com SHA, início, fim, duração e resultado. Emitir progresso periódico, CPU, memória e disco disponíveis. Permitir apenas campos sanitizados, sem credenciais, payloads ou dados pessoais.

Origem `DIST-07` · requisito `DIST-C` · nível T0.

Decisões ratificadas: D15, D16, D17.

#### Scenario: BR-CISTEPS-OK Aceite

- **WHEN** um build longo executa as etapas obrigatórias
- **THEN** o relatório identifica cada step e seu resultado, heartbeat e recursos disponíveis, sem dados proibidos

#### Scenario: BR-CISTEPS-EX Exceção

- **WHEN** uma etapa falha, deixa de emitir heartbeat ou não dispõe de uma métrica
- **THEN** registrar etapa, falha ou indisponibilidade e último progresso sanitizado, sem declarar sucesso indevido nem expor dados proibidos

### Requirement: BR-CICACHE Reutilizar cache reprodutível

A plataforma SHALL cumprir a seguinte regra. Verificar origem e chave por entradas fixadas, lock, plataforma e arquitetura. Comparar artefatos e manifestos com e sem cache. Não depender de credenciais ou cache privado upstream, guardar segredos nem dispensar provas.

Origem `DIST-05` · requisito `DIST-C` · nível T2.

Decisões ratificadas: D15, D17.

#### Scenario: BR-CICACHE-OK Aceite

- **WHEN** builds cold e warm executam com as mesmas entradas fixadas em runner compatível sem credenciais upstream
- **THEN** registrar chave, proveniência, hit ou miss, duração e equivalência dos artefatos e manifestos esperados

#### Scenario: BR-CICACHE-EX Exceção

- **WHEN** chave, proveniência ou artefatos divergem, ou o cache contém segredo
- **THEN** rejeitar a reutilização ou resultado comprometido, registrar a causa sanitizada e impedir promoção até nova prova válida

### Requirement: BR-CILIMIT Configurar duração e concorrência da CI

A plataforma SHALL cumprir a seguinte regra. Declarar timeout configurável por job conforme o perfil, limitado a 360 minutos, e política de concorrência por workflow e ref que preserve execuções necessárias à promoção; cancelar somente execuções comprovadamente obsoletas quando a política permitir, sem tratar cancelamento como PASS.

Origem `DIST-07` · requisito `DIST-C` · nível T0.

Decisões ratificadas: D15, D17.

#### Scenario: BR-CILIMIT-OK Aceite

- **WHEN** execuções de refs distintas ou de validação e promoção necessárias ocorrem simultaneamente
- **THEN** a política preserva cada execução necessária e aplica timeout configurado de até 360 minutos

#### Scenario: BR-CILIMIT-EX Exceção

- **WHEN** uma execução atinge timeout, é cancelada ou a configuração excede 360 minutos
- **THEN** registrar o motivo e bloquear o aceite correspondente, sem converter o resultado em PASS

### Requirement: BR-CIKVM Homologar execução real em KVM

A plataforma SHALL cumprir a seguinte regra. Homologar no runner KVM compatível os caminhos cold e warm, etapas, recursos e política de duração e concorrência, registrando SHA, ambiente, comandos, resultados e evidências sanitizadas; falhas de infraestrutura, timeout, cancelamento e ausência de runner permanecem identificados e não equivalem a sucesso.

Origem `DIST-08` · requisito `DIST-C` · nível T2.

Decisões ratificadas: D15, D17.

#### Scenario: BR-CIKVM-OK Aceite

- **WHEN** o runner KVM executa as provas cold e warm e os checks obrigatórios no SHA atual
- **THEN** registrar evidência reproduzível dos resultados, durações e recursos disponíveis, incluindo equivalência verificada e estado de cada check

#### Scenario: BR-CIKVM-EX Exceção

- **WHEN** o runner KVM está indisponível ou uma prova falha, expira ou é cancelada
- **THEN** registrar o motivo e o estado correspondente, manter a homologação pendente e bloquear promoção dependente
