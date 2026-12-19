# Invariantes transacionais e isolamento

## Purpose

Estabelecer critérios verificáveis para invariantes transacionais e isolamento na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: DOM-A Identidade e autoria

A plataforma SHALL validar referências canônicas prefixo + UUIDv7 e atribuir a última mudança ao ator atual.

#### Scenario: DOM-A Aceite

- **WHEN** A cria e B atualiza com a versão vigente
- **THEN** criador permanece A, último ator é B e a versão avança uma vez

#### Scenario: DOM-A Exceção

- **WHEN** a versão é obsoleta ou o prefixo está inativo
- **THEN** a operação retorna erro de domínio estável sem mutação

### Requirement: DOM-B Contexto e isolamento

A plataforma SHALL estabelecer papel e contexto transacional derivados da identidade validada.

#### Scenario: DOM-B Aceite

- **WHEN** a mesma conexão atende tenants diferentes após commit e rollback
- **THEN** cada consulta e auditoria observa somente seu contexto

#### Scenario: DOM-B Exceção

- **WHEN** falta identidade exigida ou a entidade pertence a outro tenant
- **THEN** o papel da aplicação não retorna nem modifica a linha

### Requirement: DOM-C Qualidade de dados

A plataforma SHALL validar JSONB por versão, tipo, tamanho e campos obrigatórios e explicitar país na normalização.

#### Scenario: DOM-C Aceite

- **WHEN** payload válido e telefone BR, US ou ES são recebidos
- **THEN** a versão e o resultado esperado para cada país são reproduzíveis

#### Scenario: DOM-C Exceção

- **WHEN** promotion_gates está ausente, nulo, inválido ou incompleto
- **THEN** o registro é recusado com erro identificável

### Requirement: DOM-D Projeções e trilha

A plataforma SHALL preservar linhagem e autorização da ingestão à projeção.

#### Scenario: DOM-D Aceite

- **WHEN** um DTO já publicado é reprocessado
- **THEN** o grupo operacional mantém identidade e origem sem duplicação

#### Scenario: DOM-D Exceção

- **WHEN** a revisão ou dependência obrigatória está pendente
- **THEN** a promoção fica bloqueada e deixa motivo auditável

### Requirement: BR-UUID Validar referências públicas

A plataforma SHALL validar referências públicas.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-UUID-OK Aceite

- **WHEN** um prefixo ativo referencia UUIDv7 existente
- **THEN** resolução mantém UUID real e entidade cadastrada

#### Scenario: BR-UUID-EX Exceção

- **WHEN** UUID de outra versão ou prefixo inativo entra na criação
- **THEN** recusar sem remapear referências históricas

### Requirement: BR-ACTOR Distinguir criação de edição

A plataforma SHALL distinguir criação de edição.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-ACTOR-OK Aceite

- **WHEN** B edita um registro criado por A
- **THEN** criador continua A e último ator passa a B

#### Scenario: BR-ACTOR-EX Exceção

- **WHEN** uma escrita humana não tem ator autenticado
- **THEN** recusar sem registrar autoria fictícia

### Requirement: BR-VERSION Aplicar controle otimista

A plataforma SHALL aplicar controle otimista.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-VERSION-OK Aceite

- **WHEN** uma atualização informa a versão atual
- **THEN** incrementar exatamente uma vez e devolver nova versão

#### Scenario: BR-VERSION-EX Exceção

- **WHEN** duas escritas disputam a mesma versão
- **THEN** uma vence e a outra recebe conflito sem sobrescrever a vencedora

### Requirement: BR-SD01 Inicializar exclusão lógica

A plataforma SHALL inicializar exclusão lógica.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD01-OK Aceite

- **WHEN** uma entidade sujeita a soft delete é criada
- **THEN** deleted=false e campos de exclusão nulos

#### Scenario: BR-SD01-EX Exceção

- **WHEN** a criação comum tenta iniciar a entidade apagada
- **THEN** recusar a transição inválida

### Requirement: BR-SD02 Registrar o instante da exclusão

A plataforma SHALL registrar o instante da exclusão.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD02-OK Aceite

- **WHEN** a exclusão confirma
- **THEN** deleted_at recebe o instante transacional do banco

#### Scenario: BR-SD02-EX Exceção

- **WHEN** a ação sofre rollback
- **THEN** deleted_at permanece nulo

### Requirement: BR-SD03 Atribuir exclusão ao ator

A plataforma SHALL atribuir exclusão ao ator.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD03-OK Aceite

- **WHEN** B remove registro de A
- **THEN** deleted_by_actor_id registra B

#### Scenario: BR-SD03-EX Exceção

- **WHEN** um campo de entrada atribui a remoção a C
- **THEN** rejeitar autoria fornecida pelo cliente

### Requirement: BR-SD04 Desativar registro excluído

A plataforma SHALL desativar registro excluído.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD04-OK Aceite

- **WHEN** a remoção termina
- **THEN** deleted=true e active=false no mesmo commit

#### Scenario: BR-SD04-EX Exceção

- **WHEN** um comando tenta ativar item ainda excluído
- **THEN** exigir restauração explícita

### Requirement: BR-SD05 Omitir removidos das leituras usuais

A plataforma SHALL omitir removidos das leituras usuais.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD05-OK Aceite

- **WHEN** uma página tem dois válidos e um removido
- **THEN** itens e total refletem somente os dois válidos

#### Scenario: BR-SD05-EX Exceção

- **WHEN** usuário comum pede inclusão de excluídos
- **THEN** negar a visão administrativa

### Requirement: BR-SD06 Repetir exclusão com idempotência

A plataforma SHALL repetir exclusão com idempotência.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD06-OK Aceite

- **WHEN** mesma chave e intenção reaparecem
- **THEN** repetir resposta original sem nova versão ou evento

#### Scenario: BR-SD06-EX Exceção

- **WHEN** mesma chave aponta para outro objeto
- **THEN** retornar conflito e preservar ambos os estados

### Requirement: BR-SD07 Respeitar unicidade ao restaurar

A plataforma SHALL respeitar unicidade ao restaurar.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD07-OK Aceite

- **WHEN** a chave de negócio está livre
- **THEN** restaurar a entidade com o mesmo UUID

#### Scenario: BR-SD07-EX Exceção

- **WHEN** outro registro ativo ocupa a chave
- **THEN** retornar conflito mantendo o original excluído

### Requirement: BR-SD08 Auditar restauração

A plataforma SHALL auditar restauração.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD08-OK Aceite

- **WHEN** a restauração confirma
- **THEN** limpar campos de exclusão e preservar histórico com ator e versão

#### Scenario: BR-SD08-EX Exceção

- **WHEN** a auditoria transacional falha
- **THEN** reverter a restauração

### Requirement: BR-SD09 Isolar exclusão e restauração

A plataforma SHALL isolar exclusão e restauração.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD09-OK Aceite

- **WHEN** o operador tem permissão no tenant do objeto
- **THEN** processar a transição naquele tenant

#### Scenario: BR-SD09-EX Exceção

- **WHEN** o objeto pertence a outro tenant
- **THEN** responder como ausente sem alterar versão

### Requirement: BR-SD10 Resolver exclusões concorrentes

A plataforma SHALL resolver exclusões concorrentes.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD10-OK Aceite

- **WHEN** duas chaves distintas usam a mesma versão
- **THEN** emitir um único evento de exclusão

#### Scenario: BR-SD10-EX Exceção

- **WHEN** a segunda requisição encontra versão obsoleta
- **THEN** retornar conflito sem substituir a autoria original

### Requirement: BR-SD11 Declarar política de dependentes

A plataforma SHALL declarar política de dependentes.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD11-OK Aceite

- **WHEN** o manifesto define restrição e não há dependentes ativos
- **THEN** permitir exclusão lógica

#### Scenario: BR-SD11-EX Exceção

- **WHEN** há dependente ativo sem política de cascata aprovada
- **THEN** bloquear e manter o agregado íntegro

### Requirement: BR-SD12 Separar expurgo de exclusão

A plataforma SHALL separar expurgo de exclusão.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

#### Scenario: BR-SD12-OK Aceite

- **WHEN** prazo aprovado venceu e não há retenção legal
- **THEN** somente job autorizado expurga e registra contagem

#### Scenario: BR-SD12-EX Exceção

- **WHEN** o prazo está ausente ou há retenção ativa
- **THEN** preservar dados e registrar impedimento

### Requirement: BR-CTX Limitar contexto à transação

A plataforma SHALL limitar contexto à transação.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

#### Scenario: BR-CTX-OK Aceite

- **WHEN** o pool reutiliza conexão após commit e rollback
- **THEN** cada requisição observa apenas o próprio tenant e request_id

#### Scenario: BR-CTX-EX Exceção

- **WHEN** o tenant obrigatório não foi resolvido
- **THEN** interromper antes da consulta de domínio

### Requirement: BR-RLS Aplicar políticas por papel

A plataforma SHALL aplicar políticas por papel.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

#### Scenario: BR-RLS-OK Aceite

- **WHEN** API e worker consultam fixture com dois tenants
- **THEN** cada papel vê só as linhas concedidas inclusive via views

#### Scenario: BR-RLS-EX Exceção

- **WHEN** o papel de leitura tenta gravar
- **THEN** negar a operação e manter contagens

### Requirement: BR-SCHEMA Delimitar ownership de schema

A plataforma SHALL delimitar ownership de schema.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

#### Scenario: BR-SCHEMA-OK Aceite

- **WHEN** uma entidade de domínio recebe comando público
- **THEN** a fachada api chama o dono declarado

#### Scenario: BR-SCHEMA-EX Exceção

- **WHEN** o cliente requisita tabela bruta ou ddl_status administrativo
- **THEN** negar acesso fora do papel operacional

### Requirement: BR-JSON Verificar limites e forma

A plataforma SHALL verificar limites e forma.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

#### Scenario: BR-JSON-OK Aceite

- **WHEN** objeto sob contrato base tem 65536 bytes serializados e profundidade dez
- **THEN** aceitar se satisfizer o schema declarado

#### Scenario: BR-JSON-EX Exceção

- **WHEN** o documento excede um limite ou envia null obrigatório
- **THEN** recusar antes de publicar qualquer DTO

### Requirement: BR-GATES Verificar os sete critérios de promoção

A plataforma SHALL verificar os sete critérios de promoção.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

#### Scenario: BR-GATES-OK Aceite

- **WHEN** a versão registrada contém os sete nomes distintos e decisões favoráveis
- **THEN** permitir avanço à revisão

#### Scenario: BR-GATES-EX Exceção

- **WHEN** um critério falta, se repete ou vale null
- **THEN** manter candidato bloqueado com motivo

### Requirement: BR-PHONE Normalizar telefone por região

A plataforma SHALL normalizar telefone por região.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

#### Scenario: BR-PHONE-OK Aceite

- **WHEN** números sintéticos BR, ES e US contêm região válida
- **THEN** persistir forma internacional esperada por fixture

#### Scenario: BR-PHONE-EX Exceção

- **WHEN** número nacional não tem país determinável
- **THEN** pedir contexto sem presumir código dos EUA

### Requirement: BR-SCHEMAVER Fixar schema de payload

A plataforma SHALL fixar schema de payload.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

#### Scenario: BR-SCHEMAVER-OK Aceite

- **WHEN** arquivo e registro têm mesmo ID, versão e hash
- **THEN** validar o payload com a versão referenciada

#### Scenario: BR-SCHEMAVER-EX Exceção

- **WHEN** hash diverge ou versão é desconhecida
- **THEN** quarentenar sem substituir a versão ativa

### Requirement: BR-LINEAGE Preservar proveniência

A plataforma SHALL preservar proveniência.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-LINEAGE-OK Aceite

- **WHEN** SourceHub recebe duas vezes o mesmo evento de provider
- **THEN** manter uma intenção lógica e referências à origem e versão

#### Scenario: BR-LINEAGE-EX Exceção

- **WHEN** o evento reutiliza ID com conteúdo divergente
- **THEN** registrar conflito sem sobrescrever o original

### Requirement: BR-MATRIX Separar mapeamento e promoção

A plataforma SHALL separar mapeamento e promoção.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-MATRIX-OK Aceite

- **WHEN** Matrix gera artefato aprovado para dicionário LeadFinder
- **THEN** registrar versão, evidência e responsável pela promoção

#### Scenario: BR-MATRIX-EX Exceção

- **WHEN** o dicionário mudou desde a preparação
- **THEN** exigir nova avaliação antes de aplicar

### Requirement: BR-LFG Retomar materialização por item

A plataforma SHALL retomar materialização por item.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-LFG-OK Aceite

- **WHEN** uma execução parcial reinicia após publicar dois DTOs
- **THEN** retomar pendências sem duplicar grupos ou facets

#### Scenario: BR-LFG-EX Exceção

- **WHEN** um item tem contrato incompatível
- **THEN** isolar sua falha sem marcar lote completo

### Requirement: BR-GEO Validar projeção SystemArea

A plataforma SHALL validar projeção SystemArea.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-GEO-OK Aceite

- **WHEN** aliases equivalentes apontam para a mesma área SRID 4326
- **THEN** autocomplete retorna uma sugestão com origem rastreável

#### Scenario: BR-GEO-EX Exceção

- **WHEN** coordenada está fora dos limites válidos
- **THEN** rejeitar geometria e preservar última projeção válida

### Requirement: BR-VIEW Controlar atualização de projeções

A plataforma SHALL controlar atualização de projeções.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-VIEW-OK Aceite

- **WHEN** a view materializada tem índice único elegível e refresh completo
- **THEN** publicar watermark e respeitar isolamento na leitura

#### Scenario: BR-VIEW-EX Exceção

- **WHEN** o refresh falha ou o índice necessário falta
- **THEN** preservar último resultado e indicar defasagem

### Requirement: BR-AUDIT Minimizar auditoria

A plataforma SHALL minimizar auditoria.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-AUDIT-OK Aceite

- **WHEN** um comando altera dados pessoais
- **THEN** registrar ação, referência, ator e correlação com campos permitidos

#### Scenario: BR-AUDIT-EX Exceção

- **WHEN** o comando falha antes do commit
- **THEN** não produzir log de sucesso e registrar falha sanitizada fora da transação

### Requirement: BR-INDEX Justificar índices por consulta

A plataforma SHALL justificar índices por consulta.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-INDEX-OK Aceite

- **WHEN** filtros por tenant e cursor, busca textual e vetorial possuem dataset fixo
- **THEN** comparar planos, latência, custo de escrita e recall vetorial com baseline

#### Scenario: BR-INDEX-EX Exceção

- **WHEN** uma extensão opcional não está carregada
- **THEN** marcar o perfil afetado como não homologado sem criar índice às cegas

### Requirement: BR-PART Reter partições com segurança

A plataforma SHALL reter partições com segurança.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-PART-OK Aceite

- **WHEN** uma partição antiga não tem entregas abertas e cumpriu retenção
- **THEN** registrar decisão e volume antes de removê-la

#### Scenario: BR-PART-EX Exceção

- **WHEN** há consumidor atrasado ou referência pendente
- **THEN** adiar remoção e alertar responsável

### Requirement: BR-TRIGGER Restringir efeitos transacionais

A plataforma SHALL restringir efeitos transacionais.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-TRIGGER-OK Aceite

- **WHEN** uma função altera um lote
- **THEN** trigger registra apenas efeitos locais e retorna contagem reprodutível

#### Scenario: BR-TRIGGER-EX Exceção

- **WHEN** a integração externa está indisponível
- **THEN** manter intenção durável sem aguardar rede no trigger

### Requirement: BR-EMAIL Distinguir normalização de identidade

A plataforma SHALL distinguir normalização de identidade.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

#### Scenario: BR-EMAIL-OK Aceite

- **WHEN** um endereço possui espaços periféricos e domínio em caixa alta
- **THEN** gerar chave normalizada conforme política de email e preservar original autorizado

#### Scenario: BR-EMAIL-EX Exceção

- **WHEN** após normalizar duas identidades ativas colidem
- **THEN** bloquear união automática e registrar conflito de domínio

### Requirement: BR-RPC Fixar contrato de funções e procedures

A plataforma SHALL fixar contrato de funções e procedures.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-RPC-OK Aceite

- **WHEN** cliente chama função pública com argumentos nomeados
- **THEN** devolver colunas e tipos publicados sem expor campos novos de tabela

#### Scenario: BR-RPC-EX Exceção

- **WHEN** a revisão altera tipo de retorno incompatível
- **THEN** exigir nova assinatura e migração dos consumidores

### Requirement: BR-RETENTION Aplicar retenção por finalidade

A plataforma SHALL aplicar retenção por finalidade.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

#### Scenario: BR-RETENTION-OK Aceite

- **WHEN** vence prazo aprovado de uma amostra sem impedimentos
- **THEN** remover dados pessoais elegíveis e manter contagem e referência permitidas

#### Scenario: BR-RETENTION-EX Exceção

- **WHEN** a entidade possui bloqueio de retenção
- **THEN** adiar expurgo e registrar motivo e próxima revisão
