# Governança e ponto de partida

## Purpose

Estabelecer critérios verificáveis para governança e ponto de partida na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: GOV-01 Autoridade documental

A plataforma SHALL vincular cada capacidade a fonte, responsável, estado e evidência verificável.

#### Scenario: GOV-01 Aceite

- **WHEN** uma IA entra por qualquer um dos cinco documentos
- **THEN** encontra o mesmo plano e distingue RC local, base e experimentos Prop4You

#### Scenario: GOV-01 Exceção

- **WHEN** um link interno some ou o estado accepted não tem evidência
- **THEN** o verificador falha citando caminho e campo

### Requirement: GOV-02 Baseline reproduzível

A plataforma SHALL registrar commit, digest, versões e limites das verificações sem promover resultados históricos.

#### Scenario: GOV-02 Aceite

- **WHEN** o laboratório está disponível
- **THEN** o inventário separa binários, extensões criadas, preload e funções exercitadas

#### Scenario: GOV-02 Exceção

- **WHEN** não existe runner para uma prova
- **THEN** o relatório registra BLOCKED com motivo e mantém a prova aberta

### Requirement: GOV-03 Orientação para agentes

A plataforma SHALL fornecer roteiros e templates portáveis por frente com verificação antes de alterar arquivos.

#### Scenario: GOV-03 Aceite

- **WHEN** um agente inicia uma nova função SQL
- **THEN** encontra exemplo, checklist, teste e regra de migration incremental

#### Scenario: GOV-03 Exceção

- **WHEN** dois agentes reivindicam o mesmo arquivo
- **THEN** a segunda tarefa fica aguardando divisão explícita de escopo

### Requirement: BR-MAP Manter catálogo canônico

A plataforma SHALL cumprir a seguinte regra. Derivar cinco entradas canônicas do catálogo com estado, owner, link, SHA e evidência; divergências bloqueiam publicação documental.

Origem `AI-01` · requisito `GOV-01` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-MAP-OK Aceite

- **WHEN** o índice é regenerado
- **THEN** os cinco documentos de entrada apontam ao mesmo estado e SHA

#### Scenario: BR-MAP-EX Exceção

- **WHEN** um link interno quebra ou uma prova fica órfã
- **THEN** falhar com caminho e identificador

### Requirement: BR-ADR Fixar fronteiras arquiteturais

A plataforma SHALL cumprir a seguinte regra. Manter uma instância, FDW futuro e fronteiras aprovadas; mudança de topologia exige ADR com métrica e aprovação posterior.

Origem `AI-01` · requisito `GOV-01` · nível T0.

Decisões ratificadas: D02, D17.

#### Scenario: BR-ADR-OK Aceite

- **WHEN** um agente cria um módulo
- **THEN** localizar decisão de instância única, ownership SQL e contrato HTTP

#### Scenario: BR-ADR-EX Exceção

- **WHEN** o projeto propõe FDW ou segundo cluster
- **THEN** manter fora desta fase até ADR e métrica

### Requirement: BR-BASELINE Distinguir evidência histórica

A plataforma SHALL cumprir a seguinte regra. Distinguir evidência histórica de prova atual por SHA, digest, ambiente e versão; ausência de runner fica BLOCKED.

Origem `AI-01` · requisito `GOV-02` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-BASELINE-OK Aceite

- **WHEN** o relatório registra RC1 local
- **THEN** mostrar escopo e versão separados do último commit

#### Scenario: BR-BASELINE-EX Exceção

- **WHEN** alguém atribui PASS histórico a outra imagem
- **THEN** rejeitar a promoção por divergência de digest

### Requirement: BR-TRACE Manter cobertura verificável

A plataforma SHALL cumprir a seguinte regra. Vincular origem, decisão aprovada, regra, cenários, tarefa, nível e revisão semântica versionada; invalidar revisão quando conteúdo muda.

Origem `AI-01` · requisito `GOV-02` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-TRACE-OK Aceite

- **WHEN** origem, decisão, regra, cenários, tarefa e revisão estão ligados à versão
- **THEN** gerar matriz estrutural e semântica com hashes

#### Scenario: BR-TRACE-EX Exceção

- **WHEN** vínculo some ou conteúdo muda sem revisão
- **THEN** falhar gate documental

### Requirement: BR-READY Definir prontidão de tarefa

A plataforma SHALL cumprir a seguinte regra. Selecionar tarefa com dependências, owner, arquivos, critérios, prova e estado; conflito de edição exige divisão explícita.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-READY-OK Aceite

- **WHEN** um agente seleciona trabalho
- **THEN** identificar escopo, dependências, owner, aceite, prova e arquivos reservados

#### Scenario: BR-READY-EX Exceção

- **WHEN** há conflito de escrita entre sessões
- **THEN** serializar ou dividir o trabalho antes de editar

### Requirement: BR-GUIDE Publicar instruções portáveis

A plataforma SHALL cumprir a seguinte regra. Disponibilizar guias portáveis com pré-requisitos, comandos, contratos e caminhos reais para clone limpo.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-GUIDE-OK Aceite

- **WHEN** um clone limpo inicia pelo AGENTS.md
- **THEN** encontrar guias de design SQL, review, migrations, filas, API, performance e laboratórios com exemplos

#### Scenario: BR-GUIDE-EX Exceção

- **WHEN** um template cita comando indisponível
- **THEN** declarar pré-requisito e corrigir exemplo antes da publicação

### Requirement: BR-DONE Exigir evidência independente

A plataforma SHALL cumprir a seguinte regra. Concluir tarefa somente com evidência de todos os cenários obrigatórios, nível exigido, revisão independente e SHA; documental aprovado não equivale a PASS funcional.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-DONE-OK Aceite

- **WHEN** regra implementada tem todos os cenários provados no nível requerido
- **THEN** registrar evidência, SHA e revisão independente antes de fechar tarefa

#### Scenario: BR-DONE-EX Exceção

- **WHEN** prova ausente ou BLOCKED ou falta revisão
- **THEN** manter tarefa aberta e impedir archive

### Requirement: BR-NAMING Validar nomes de artefatos

A plataforma SHALL cumprir a seguinte regra. Reservar prefixo numérico por pacote, nomes estáveis e snake_case; nunca renumerar migration já aplicada.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D10, D17.

#### Scenario: BR-NAMING-OK Aceite

- **WHEN** um agente propõe novo DDL
- **THEN** exigir prefixo numérico único de quatro dígitos e nome snake_case por pacote

#### Scenario: BR-NAMING-EX Exceção

- **WHEN** o número já foi reservado em outra entrega
- **THEN** interromper integração até reordenar as migrations ainda inéditas

### Requirement: BR-REVIEW Separar autoria e revisão

A plataforma SHALL cumprir a seguinte regra. Revisor independente verifica diff, regra e evidência por cenário; alteração relevante invalida aceite anterior.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-REVIEW-OK Aceite

- **WHEN** um revisor independente confronta diff, regra e evidência
- **THEN** registrar parecer por cenário com commit e ação corretiva quando necessária

#### Scenario: BR-REVIEW-EX Exceção

- **WHEN** a evidência passou antes de uma alteração posterior relevante
- **THEN** invalidar aceite anterior e repetir testes afetados
### Requirement: BR-SEMANTIC Versionar revisão de regra

A plataforma SHALL cumprir a seguinte regra. Cada ID liga decisões aprovadas, justificativa semântica e hash do conteúdo de regra e cenários; revisão muda quando conteúdo muda; cobertura não implica testes executados.

Origem `AI-01` · requisito `GOV-02` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-SEMANTIC-OK Aceite

- **WHEN** texto aprovado corresponde ao hash e vínculos
- **THEN** gate documental confirma cobertura e revisão

#### Scenario: BR-SEMANTIC-EX Exceção

- **WHEN** cenário muda após revisão
- **THEN** bloquear gate até nova revisão

### Requirement: BR-SCOPECHANGE Revisar alteração de escopo

A plataforma SHALL cumprir a seguinte regra. Preservar baseline de IDs anterior, registrar adições e remoções justificadas, decisão de owner e revisão por diff; hash sozinho não autoriza redução.

Origem `AI-01` · requisito `GOV-02` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-SCOPECHANGE-OK Aceite

- **WHEN** nova regra aprovada expande catálogo
- **THEN** matriz e registro de revisão crescem juntos

#### Scenario: BR-SCOPECHANGE-EX Exceção

- **WHEN** ID anterior desaparece sem mudança de escopo aprovada
- **THEN** reprovar comparação com baseline

### Requirement: BR-EVIDENCE Separar estados de evidência

A plataforma SHALL cumprir a seguinte regra. Registrar status documental e de implementação separadamente de PASS/FAIL/BLOCKED dos testes; cada cenário exige SHA, nível, comando, esperado, observado e revisor.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-EVIDENCE-OK Aceite

- **WHEN** todos os documentos revisados mas runtime não existe
- **THEN** marcar documental revisado e evidência funcional pendente

#### Scenario: BR-EVIDENCE-EX Exceção

- **WHEN** agente tenta encerrar task sem prova
- **THEN** manter aberta

### Requirement: BR-DOCSYNC Sincronizar as entradas a cada alteração

A plataforma SHALL cumprir a seguinte regra. Toda alteração de comportamento inclui no mesmo PR o impacto em docs e regenera as cinco entradas a partir das fontes com responsável, estado e evidência. Mudança de fluxo exige revisar os Mermaid e validar sua sintaxe.

Origem `AI-01` · requisito `GOV-01` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-DOCSYNC-OK Aceite

- **WHEN** a fonte ou o fluxo de decisão muda e os resumos e diagramas são regenerados
- **THEN** os cinco pontos indicam a mesma revisão de conteúdo e o diagrama representa os caminhos normais e excepcionais

#### Scenario: BR-DOCSYNC-EX Exceção

- **WHEN** uma alteração de contrato não inclui documentação, o resumo diverge ou o Mermaid é inválido
- **THEN** falhar com documento ou verificação afetada antes da integração

### Requirement: BR-AGENTROLE Distribuir autoria e revisão

A plataforma SHALL cumprir a seguinte regra. Para esta wave reservar escopo e worktree antes da execução. Terra 6.1 high implementa e Sol 6.2 high revisa em contexto independente, sem herdar o raciocínio do autor. Registrar identidade, modelo, esforço, SHA e veredito.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-AGENTROLE-OK Aceite

- **WHEN** a tarefa está liberada e autor e revisor trabalham em contextos independentes
- **THEN** entregar ao revisor diff, regras, cenários e provas e vincular o parecer à revisão examinada

#### Scenario: BR-AGENTROLE-EX Exceção

- **WHEN** o modelo designado está indisponível, o autor tenta se aprovar ou duas reservas colidem
- **THEN** sinalizar bloqueio com responsável e motivo, sem troca silenciosa de modelo ou aceite

### Requirement: BR-AGENTPROOF Revalidar os dois pareceres

A plataforma SHALL cumprir a seguinte regra. Exigir parecer técnico e parecer semântico independentes antes do aceite desta wave. Divergência ou mudança de conteúdo relevante reabre os cenários afetados.

Origem `AI-01` · requisito `GOV-03` · nível T0.

Decisões ratificadas: D17.

#### Scenario: BR-AGENTPROOF-OK Aceite

- **WHEN** os revisores confrontam implementação e escopo com o mesmo SHA e a mesma evidência
- **THEN** registrar as duas decisões e manter a prova funcional separada da aprovação de specs

#### Scenario: BR-AGENTPROOF-EX Exceção

- **WHEN** um parecer aponta contradição ou refere outro SHA
- **THEN** impedir encerramento, encaminhar correção e repetir revisão independente sobre o novo diff
