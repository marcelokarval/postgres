# Instalação atômica e laboratório isolado

## Purpose

Estabelecer critérios verificáveis para instalação atômica e laboratório isolado na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DDL-A Plano determinístico

A plataforma SHALL resolver IDs estáveis, dependências, ordem e checksum antes da execução.

#### Scenario: DDL-A Aceite

- **WHEN** duas pastas homônimas têm IDs diferentes
- **THEN** dry-run lista arquivos qualificados em ordem estável sem abrir conexão

#### Scenario: DDL-A Exceção

- **WHEN** há ciclo, drift, schema de tracking incompatível ou colisão de ID
- **THEN** o plano aborta antes do primeiro DDL mutante

### Requirement: DDL-B Commit consistente

A plataforma SHALL garantir atomicidade de cada arquivo transacional e ledger no mesmo backend SQL, com protocolo separado para operações não transacionais.

#### Scenario: DDL-B Aceite

- **WHEN** dois instaladores aplicam a mesma revisão
- **THEN** há um efeito e uma linha aplicada por arquivo

#### Scenario: DDL-B Exceção

- **WHEN** ocorre falha antes da confirmação de arquivo transacional ou indisponibilidade de tracking
- **THEN** o mesmo arquivo não fica aplicado sem registro e a retomada converge

### Requirement: DDL-C Laboratórios descartáveis

A plataforma SHALL limitar reset a recursos de laboratório identificados e exclusivos da tarefa.

#### Scenario: DDL-C Aceite

- **WHEN** dois worktrees executam provas
- **THEN** cada um usa base e diretório próprios e compara migrations ao manifesto

#### Scenario: DDL-C Exceção

- **WHEN** o destino é compartilhado, ambíguo ou sem marcador de laboratório
- **THEN** a prova aborta antes de encerrar sessões ou remover dados

### Requirement: BR-PLAN Resolver o grafo de pacotes

A plataforma SHALL cumprir a seguinte regra. Resolver manifesto versionado por ID qualificado, dependências, ordem, hash, capacidades e modo transacional; dry-run offline sem DDL.

Origem `DDL-01` · requisito `DDL-A` · nível T0.

Decisões ratificadas: D10.

#### Scenario: BR-PLAN-OK Aceite

- **WHEN** dois pacotes homônimos têm IDs distintos e dependências válidas
- **THEN** dry-run lista IDs, ordem, hashes e modos sem abrir conexão

#### Scenario: BR-PLAN-EX Exceção

- **WHEN** há ciclo, colisão de ID ou dependência desconhecida
- **THEN** abortar com cadeia de dependências antes da mutação

### Requirement: BR-DRIFT Preservar migrations instaladas

A plataforma SHALL cumprir a seguinte regra. Mapear IDs históricos sem reexecutar arquivo aplicado; validar ledger, checksum e dependências antes do primeiro DDL mutante.

Origem `DDL-01` · requisito `DDL-A` · nível T0.

Decisões ratificadas: D10.

#### Scenario: BR-DRIFT-OK Aceite

- **WHEN** um banco legado reconhece o mesmo pacote e checksum
- **THEN** mapear ID histórico e ignorar arquivo já aplicado

#### Scenario: BR-DRIFT-EX Exceção

- **WHEN** um arquivo aplicado mudou ou a origem é ambígua
- **THEN** recusar o plano inteiro antes de aplicar pendências

### Requirement: BR-LOCK Serializar instaladores concorrentes

A plataforma SHALL cumprir a seguinte regra. Usar lock coordenador por banco e ledger, mantido durante apply; timeout não escreve objetos e o próximo instalador relê estado.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

Decisões ratificadas: D10.

#### Scenario: BR-LOCK-OK Aceite

- **WHEN** dois processos disputam a mesma revisão
- **THEN** o segundo revalida o ledger após o lock e ignora o commit anterior

#### Scenario: BR-LOCK-EX Exceção

- **WHEN** o lock excede o prazo configurado
- **THEN** retornar erro recuperável sem executar a revisão

### Requirement: BR-ATOM Confirmar DDL e ledger juntos

A plataforma SHALL cumprir a seguinte regra. Para arquivo transacional, objetos e sucesso no ledger confirmam na mesma transação; falha reverte ambos e permite retomada.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

Decisões ratificadas: D10.

#### Scenario: BR-ATOM-OK Aceite

- **WHEN** arquivo marcado transacional confirma objetos e ledger
- **THEN** ambos aparecem no mesmo commit

#### Scenario: BR-ATOM-EX Exceção

- **WHEN** ledger falha antes do commit
- **THEN** rollback dos objetos e do ledger, tentativa falha separada

### Requirement: BR-RESUME Isolar operações não transacionais

A plataforma SHALL cumprir a seguinte regra. Para operação não transacional declarar precondição, estado pendente, verificação posterior e procedimento de recuperação; sucesso só após validar resultado.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

Decisões ratificadas: D10.

#### Scenario: BR-RESUME-OK Aceite

- **WHEN** operação não transacional deixa índice válido e ledger pendente
- **THEN** verificar definição e confirmar sucesso após pós-condição

#### Scenario: BR-RESUME-EX Exceção

- **WHEN** índice inválido ou definição divergente
- **THEN** manter pendência e bloquear dependentes até procedimento específico

### Requirement: BR-RESET Exigir posse do laboratório

A plataforma SHALL cumprir a seguinte regra. Limpar somente recurso descartável com marcador, proprietário, destino e consentimento explícito; alvo ambíguo interrompe antes de qualquer limpeza.

Origem `DIST-08` · requisito `DDL-C` · nível T2.

Decisões ratificadas: D14.

#### Scenario: BR-RESET-OK Aceite

- **WHEN** o ID da tarefa coincide com marcador e alvo descartável
- **THEN** limpar somente recursos da tarefa após opção explícita

#### Scenario: BR-RESET-EX Exceção

- **WHEN** o marcador falta ou aponta para banco compartilhado
- **THEN** abortar antes de terminar sessões

### Requirement: BR-REAPPLY Verificar manifesto integral

A plataforma SHALL cumprir a seguinte regra. Reaplicar manifesto completo deve executar zero migrations já confirmadas e conferir todos os hashes e IDs.

Origem `DIST-08` · requisito `DDL-C` · nível T2.

Decisões ratificadas: D10.

#### Scenario: BR-REAPPLY-OK Aceite

- **WHEN** uma nova migration eleva o total de dez para onze
- **THEN** o segundo apply executa zero alterações e confirma os onze hashes

#### Scenario: BR-REAPPLY-EX Exceção

- **WHEN** a contagem confere mas um nome diverge
- **THEN** falhar indicando o arquivo ausente
### Requirement: BR-LEDGER Versionar ledger e histórico de tentativas

A plataforma SHALL cumprir a seguinte regra. Manifesto e ledger têm versões explícitas; tentativa falha não é estado aplicado, e mapeamento legado precisa de prova.

Origem `DDL-01` · requisito `DDL-A` · nível T0.

Decisões ratificadas: D10.

#### Scenario: BR-LEDGER-OK Aceite

- **WHEN** upgrade do ledger com IDs históricos inequívocos
- **THEN** preservar checksums e relatar tentativas separadas

#### Scenario: BR-LEDGER-EX Exceção

- **WHEN** registro histórico ambíguo ou versão de ledger desconhecida
- **THEN** abortar antes da aplicação

### Requirement: BR-NONTRANS Retomar operações não transacionais

A plataforma SHALL cumprir a seguinte regra. Manter procedimento separado, intenção pendente e pós-condição verificável para cada operação que não cabe em transação.

Origem `DDL-01` · requisito `DDL-B` · nível T2.

Decisões ratificadas: D10.

#### Scenario: BR-NONTRANS-OK Aceite

- **WHEN** processo cai depois de criar objeto válido mas antes do ledger
- **THEN** verificar definição exata e confirmar adoção uma vez

#### Scenario: BR-NONTRANS-EX Exceção

- **WHEN** objeto existente é incompatível
- **THEN** manter pendente e exigir correção específica sem aplicar dependentes
