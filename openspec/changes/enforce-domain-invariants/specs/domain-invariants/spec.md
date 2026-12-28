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

- **WHEN** a política promotion_gates é inválida ou o candidato possui avaliações incompletas
- **THEN** recusar política inválida ou manter candidato pendente sem promover, com motivo identificável

### Requirement: DOM-D Projeções e trilha

A plataforma SHALL preservar linhagem e autorização da ingestão à projeção.

#### Scenario: DOM-D Aceite

- **WHEN** um DTO já publicado é reprocessado
- **THEN** o grupo operacional mantém identidade e origem sem duplicação

#### Scenario: DOM-D Exceção

- **WHEN** a revisão ou dependência obrigatória está pendente
- **THEN** a promoção fica bloqueada e deixa motivo auditável

### Requirement: BR-UUID Validar referências públicas

A plataforma SHALL cumprir a seguinte regra. Gerar UUIDv7 para novas referências, manter mapeamento prefixo/entidade imutável; registros legados válidos permanecem resolvíveis, prefixo inativo impede novas criações.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D05.

#### Scenario: BR-UUID-OK Aceite

- **WHEN** referência legada válida e nova UUIDv7 resolvem no catálogo
- **THEN** preservar ambas, identidades e mapeamentos históricos

#### Scenario: BR-UUID-EX Exceção

- **WHEN** prefixo inativo ou UUID não v7 é usado para nova criação
- **THEN** recusar criação sem invalidar referência histórica

### Requirement: BR-ACTOR Distinguir criação de edição

A plataforma SHALL cumprir a seguinte regra. Criador permanece imutável; toda mutação registra principal humano, serviço, scheduler ou importação autorizada, com identidade de execução e origem histórica distintas.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D02, D03.

#### Scenario: BR-ACTOR-OK Aceite

- **WHEN** serviço autorizado edita registro de A
- **THEN** criador permanece A, último ator é serviço validado

#### Scenario: BR-ACTOR-EX Exceção

- **WHEN** escrita sem principal ou com identidade de terceiro na entrada
- **THEN** recusar sem mutação

### Requirement: BR-VERSION Aplicar controle otimista

A plataforma SHALL cumprir a seguinte regra. Cada mutação efetiva incrementa versão uma vez por mecanismo único e compare-and-swap; repetição idempotente e falha não incrementam.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D02, D04.

#### Scenario: BR-VERSION-OK Aceite

- **WHEN** uma atualização informa a versão atual
- **THEN** incrementar exatamente uma vez e devolver nova versão

#### Scenario: BR-VERSION-EX Exceção

- **WHEN** duas escritas disputam a mesma versão
- **THEN** uma vence e a outra recebe conflito sem sobrescrever a vencedora

### Requirement: BR-SD01 Inicializar exclusão lógica

A plataforma SHALL cumprir a seguinte regra. Criar entidades com deleted=false, campos de exclusão nulos e estado active conforme contrato de criação.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-SD01-OK Aceite

- **WHEN** uma entidade sujeita a soft delete é criada
- **THEN** deleted=false e campos de exclusão nulos

#### Scenario: BR-SD01-EX Exceção

- **WHEN** a criação comum tenta iniciar a entidade apagada
- **THEN** recusar a transição inválida

### Requirement: BR-SD02 Registrar o instante da exclusão

A plataforma SHALL cumprir a seguinte regra. Registrar deleted_at pelo relógio transacional do banco; rollback preserva integralmente estado anterior.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-SD02-OK Aceite

- **WHEN** exclusão de registro ativo confirma
- **THEN** deleted_at recebe instante transacional

#### Scenario: BR-SD02-EX Exceção

- **WHEN** transação de exclusão sofre rollback
- **THEN** todos os campos e versão permanecem como antes

### Requirement: BR-SD03 Atribuir exclusão ao ator

A plataforma SHALL cumprir a seguinte regra. Preencher deleted_by com principal validado, nunca com autoria escolhida pelo cliente.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04, D03.

#### Scenario: BR-SD03-OK Aceite

- **WHEN** B remove registro de A
- **THEN** deleted_by_actor_id registra B

#### Scenario: BR-SD03-EX Exceção

- **WHEN** um campo de entrada atribui a remoção a C
- **THEN** rejeitar autoria fornecida pelo cliente

### Requirement: BR-SD04 Desativar registro excluído

A plataforma SHALL cumprir a seguinte regra. Excluir seta deleted=true, active=false e fecha intervalo de atividade se ativo; preserva evidência anterior; ativação exige restauração prévia.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-SD04-OK Aceite

- **WHEN** registro ativo é excluído
- **THEN** deleted=true, active=false e deactivated_at coerente com fechamento da atividade

#### Scenario: BR-SD04-EX Exceção

- **WHEN** comando tenta ativar registro excluído
- **THEN** exigir restauração inativa antes de ativar

### Requirement: BR-SD05 Omitir removidos das leituras usuais

A plataforma SHALL cumprir a seguinte regra. Listagem operacional retorna ativos não excluídos por padrão; filtro inativo, excluído e todos exige contrato e autorização, com contagem sob o mesmo filtro.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04, D03.

#### Scenario: BR-SD05-OK Aceite

- **WHEN** fixture contém ativo, inativo e excluído
- **THEN** consulta operacional padrão retorna apenas ativo e total filtrado

#### Scenario: BR-SD05-EX Exceção

- **WHEN** usuário sem permissão pede inativos ou excluídos
- **THEN** get/list recusa filtro administrativo sem revelar linhas

### Requirement: BR-SD06 Repetir exclusão com idempotência

A plataforma SHALL cumprir a seguinte regra. Identificar exclusão por escopo, principal, operação e chave, incluindo alvo na intenção canônica; mesma identidade repete resultado, divergência retorna conflito.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D06.

#### Scenario: BR-SD06-OK Aceite

- **WHEN** mesma chave e intenção reaparecem
- **THEN** repetir resposta original sem nova versão ou evento

#### Scenario: BR-SD06-EX Exceção

- **WHEN** mesma chave aponta para outro objeto
- **THEN** retornar conflito e preservar ambos os estados

### Requirement: BR-SD07 Respeitar unicidade ao restaurar

A plataforma SHALL cumprir a seguinte regra. Restaurar preserva UUID, respeita política de unicidade declarada por entidade e retorna conflito sem mutação se chave indisponível.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D05, D04.

#### Scenario: BR-SD07-OK Aceite

- **WHEN** chave elegível está livre conforme política da entidade
- **THEN** restaurar mesmo UUID em estado inativo

#### Scenario: BR-SD07-EX Exceção

- **WHEN** chave reutilizável está ocupada por registro não excluído
- **THEN** retornar 409 mantendo excluído

### Requirement: BR-SD08 Auditar restauração

A plataforma SHALL cumprir a seguinte regra. Restaurar deixa deleted=false, active=false, limpa campos de exclusão e registra histórico e versão; ativação posterior é comando separado.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-SD08-OK Aceite

- **WHEN** restauração autorizada confirma na versão vigente
- **THEN** deleted=false, active=false, campos de exclusão nulos, histórico e versão preservados

#### Scenario: BR-SD08-EX Exceção

- **WHEN** auditoria transacional falha
- **THEN** reverter a restauração integral

### Requirement: BR-SD09 Isolar exclusão e restauração

A plataforma SHALL cumprir a seguinte regra. Aplicar o mesmo escopo à exclusão e restauração; objeto fora do escopo do principal é tratado como ausente.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D03.

#### Scenario: BR-SD09-OK Aceite

- **WHEN** o operador tem permissão no tenant do objeto
- **THEN** processar a transição naquele tenant

#### Scenario: BR-SD09-EX Exceção

- **WHEN** o objeto pertence a outro tenant
- **THEN** responder como ausente sem alterar versão

### Requirement: BR-SD10 Resolver exclusões concorrentes

A plataforma SHALL cumprir a seguinte regra. Serializar edição, exclusão e restauração por versão vigente; uma transição vence, outra retorna conflito, salvo replay idempotente.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04, D06.

#### Scenario: BR-SD10-OK Aceite

- **WHEN** edição e exclusão disputam mesma versão
- **THEN** uma transição confirma e incrementa versão uma vez

#### Scenario: BR-SD10-EX Exceção

- **WHEN** segunda operação tem versão obsoleta e chave distinta
- **THEN** retornar conflito sem substituir resultado anterior

### Requirement: BR-SD11 Declarar política de dependentes

A plataforma SHALL cumprir a seguinte regra. Declarar política por relacionamento; restringir exclusão diante de dependentes ativos por padrão; cascata lógica somente aprovada e atômica.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04, D05.

#### Scenario: BR-SD11-OK Aceite

- **WHEN** o manifesto define restrição e não há dependentes ativos
- **THEN** permitir exclusão lógica

#### Scenario: BR-SD11-EX Exceção

- **WHEN** há dependente ativo sem política de cascata aprovada
- **THEN** bloquear e manter o agregado íntegro

### Requirement: BR-SD12 Separar expurgo de exclusão

A plataforma SHALL cumprir a seguinte regra. Separar expurgo autorizado de exclusão lógica; exigir prazo aprovado, ausência de impedimentos, referencial íntegro e evidência minimizada.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D16.

#### Scenario: BR-SD12-OK Aceite

- **WHEN** prazo aprovado venceu e não há retenção legal
- **THEN** somente job autorizado expurga e registra contagem

#### Scenario: BR-SD12-EX Exceção

- **WHEN** o prazo está ausente ou há retenção ativa
- **THEN** preservar dados e registrar impedimento

### Requirement: BR-CTX Limitar contexto à transação

A plataforma SHALL cumprir a seguinte regra. Estabelecer contexto validado de principal, organização e workspace conforme classificação do objeto; escopo transacional termina em commit ou rollback.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

Decisões ratificadas: D02, D03.

#### Scenario: BR-CTX-OK Aceite

- **WHEN** o pool reutiliza conexão após commit e rollback
- **THEN** cada requisição observa apenas o próprio tenant e request_id

#### Scenario: BR-CTX-EX Exceção

- **WHEN** o tenant obrigatório não foi resolvido
- **THEN** interromper antes da consulta de domínio

### Requirement: BR-RLS Aplicar políticas por papel

A plataforma SHALL cumprir a seguinte regra. Aplicar matriz de acesso por papel e classificação em tabelas e superfícies de leitura; testar isolamento com papéis efetivos e fixtures de dois tenants.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

Decisões ratificadas: D03, D12.

#### Scenario: BR-RLS-OK Aceite

- **WHEN** API e worker consultam fixture com dois tenants
- **THEN** cada papel vê só as linhas concedidas inclusive via views

#### Scenario: BR-RLS-EX Exceção

- **WHEN** o papel de leitura tenta gravar
- **THEN** negar a operação e manter contagens

### Requirement: BR-SCHEMA Delimitar ownership de schema

A plataforma SHALL cumprir a seguinte regra. Declarar owner e classificação por entidade, views, RPC, eventos e filas; fachada pública chama somente contratos permitidos.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

Decisões ratificadas: D02, D03.

#### Scenario: BR-SCHEMA-OK Aceite

- **WHEN** uma entidade de domínio recebe comando público
- **THEN** a fachada api chama o dono declarado

#### Scenario: BR-SCHEMA-EX Exceção

- **WHEN** o cliente requisita tabela bruta ou ddl_status administrativo
- **THEN** negar acesso fora do papel operacional

### Requirement: BR-JSON Verificar limites e forma

A plataforma SHALL cumprir a seguinte regra. Validar schema, tipo, limites de bytes e profundidade por categoria; default 64KiB e dez níveis para metadata base, corpus bruto exige contrato próprio.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D11.

#### Scenario: BR-JSON-OK Aceite

- **WHEN** metadata base respeita 65536 bytes conforme serialização JSONB UTF-8 e profundidade dez conforme helper documentado
- **THEN** aceitar se schema e contrato válidos

#### Scenario: BR-JSON-EX Exceção

- **WHEN** payload excede limite da sua categoria ou omite campo obrigatório
- **THEN** recusar antes da publicação ou quarentenar bruto conforme categoria

### Requirement: BR-GATES Verificar os sete critérios de promoção

A plataforma SHALL cumprir a seguinte regra. Validar política com exatamente sete chaves canônicas distintas; candidato incompleto pode existir em revisão, promoção requer todos os sete aprovados.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATES-OK Aceite

- **WHEN** política contém as sete chaves canônicas e candidato tem sete avaliações favoráveis atuais
- **THEN** permitir avanço à revisão, aplicar somente com aprovação

#### Scenario: BR-GATES-EX Exceção

- **WHEN** política tem chave inválida ou candidato tem avaliação faltante
- **THEN** rejeitar política inválida ou preservar candidato pendente sem promover

### Requirement: BR-PHONE Normalizar telefone por região

A plataforma SHALL cumprir a seguinte regra. Normalizar com região explícita quando necessária, validar formato internacional, manter original autorizado e extensão separada; região ambígua impede normalização.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-PHONE-OK Aceite

- **WHEN** números sintéticos BR, ES e US contêm região válida
- **THEN** persistir forma internacional esperada por fixture

#### Scenario: BR-PHONE-EX Exceção

- **WHEN** número nacional não tem país determinável
- **THEN** pedir contexto sem presumir código dos EUA

### Requirement: BR-SCHEMAVER Fixar schema de payload

A plataforma SHALL cumprir a seguinte regra. Versão publicada é imutável por ID/hash; ativar, depreciar e evoluir via versão explícita; payload desconhecido permanece em quarentena.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D11, D18.

#### Scenario: BR-SCHEMAVER-OK Aceite

- **WHEN** arquivo e registro têm mesmo ID, versão e hash
- **THEN** validar o payload com a versão referenciada

#### Scenario: BR-SCHEMAVER-EX Exceção

- **WHEN** hash diverge ou versão é desconhecida
- **THEN** quarentenar sem substituir a versão ativa

### Requirement: BR-LINEAGE Preservar proveniência

A plataforma SHALL cumprir a seguinte regra. Deduplicar por origem, identidade externa, classe e versão definidas pelo provider; armazenar referência e hash; divergência não sobrescreve evidência.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18, D06.

#### Scenario: BR-LINEAGE-OK Aceite

- **WHEN** SourceHub recebe duas vezes o mesmo evento de provider
- **THEN** manter uma intenção lógica e referências à origem e versão

#### Scenario: BR-LINEAGE-EX Exceção

- **WHEN** o evento reutiliza ID com conteúdo divergente
- **THEN** registrar conflito sem sobrescrever o original

### Requirement: BR-MATRIX Separar mapeamento e promoção

A plataforma SHALL cumprir a seguinte regra. Matrix prepara evidência e artefato de mudança, LeadFinder é dono do dicionário; aprovação versionada e aplicação com versão esperada.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18, D02.

#### Scenario: BR-MATRIX-OK Aceite

- **WHEN** Matrix gera artefato aprovado para dicionário LeadFinder
- **THEN** registrar versão, evidência e responsável pela promoção

#### Scenario: BR-MATRIX-EX Exceção

- **WHEN** o dicionário mudou desde a preparação
- **THEN** exigir nova avaliação antes de aplicar

### Requirement: BR-LFG Retomar materialização por item

A plataforma SHALL cumprir a seguinte regra. Materializar por identidade do DTO e versão, com estados de item e lote; falha parcial deixa lote incompleto e retomada somente pendências.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-LFG-OK Aceite

- **WHEN** uma execução parcial reinicia após publicar dois DTOs
- **THEN** retomar pendências sem duplicar grupos ou facets

#### Scenario: BR-LFG-EX Exceção

- **WHEN** um item tem contrato incompatível
- **THEN** isolar sua falha sem marcar lote completo

### Requirement: BR-GEO Validar projeção SystemArea

A plataforma SHALL cumprir a seguinte regra. SystemArea é projeção de referência atual, com ownership explícito, aliases deduplicados, SRID e bounds válidos, ordenação determinística e limite.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GEO-OK Aceite

- **WHEN** aliases equivalentes apontam para a mesma área SRID 4326
- **THEN** autocomplete retorna uma sugestão com origem rastreável

#### Scenario: BR-GEO-EX Exceção

- **WHEN** coordenada está fora dos limites válidos
- **THEN** rejeitar geometria e preservar última projeção válida

### Requirement: BR-VIEW Controlar atualização de projeções

A plataforma SHALL cumprir a seguinte regra. Publicar projeções com escopo explícito, acesso controlado, watermark e limite de defasagem; refresh falho mantém versão anterior sinalizada.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D12, D03.

#### Scenario: BR-VIEW-OK Aceite

- **WHEN** projeção materializada tem índice elegível e refresh válido sob escopo definido
- **THEN** publicar watermark e leitura autorizada

#### Scenario: BR-VIEW-EX Exceção

- **WHEN** refresh falha ou índice necessário falta
- **THEN** preservar resultado anterior com indicação de idade e política de disponibilidade

### Requirement: BR-AUDIT Minimizar auditoria

A plataforma SHALL cumprir a seguinte regra. Auditar transições confirmadas atomicamente com identidade e correlação; tentativas falhas registradas separadamente; conteúdo limitado por finalidade e retenção.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D02, D16.

#### Scenario: BR-AUDIT-OK Aceite

- **WHEN** um comando altera dados pessoais
- **THEN** registrar ação, referência, ator e correlação com campos permitidos

#### Scenario: BR-AUDIT-EX Exceção

- **WHEN** o comando falha antes do commit
- **THEN** não produzir log de sucesso e registrar falha sanitizada fora da transação

### Requirement: BR-INDEX Justificar índices por consulta

A plataforma SHALL cumprir a seguinte regra. Justificar índices por consultas e fixtures fixadas, medir plano, escrita, latência e recall quando aplicável; sem capacidade obrigatória, bloquear perfil.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D15, D12.

#### Scenario: BR-INDEX-OK Aceite

- **WHEN** filtros por tenant e cursor, busca textual e vetorial possuem dataset fixo
- **THEN** comparar planos, latência, custo de escrita e recall vetorial com baseline

#### Scenario: BR-INDEX-EX Exceção

- **WHEN** uma extensão opcional não está carregada
- **THEN** marcar o perfil afetado como não homologado sem criar índice às cegas

### Requirement: BR-PART Reter partições com segurança

A plataforma SHALL cumprir a seguinte regra. Remover partições somente após prazo aprovado, verificação de referências, entregas, bloqueios e backup quando exigido.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D16, D07.

#### Scenario: BR-PART-OK Aceite

- **WHEN** uma partição antiga não tem entregas abertas e cumpriu retenção
- **THEN** registrar decisão e volume antes de removê-la

#### Scenario: BR-PART-EX Exceção

- **WHEN** há consumidor atrasado ou referência pendente
- **THEN** adiar remoção e alertar responsável

### Requirement: BR-TRIGGER Restringir efeitos transacionais

A plataforma SHALL cumprir a seguinte regra. Triggers executam efeitos locais transacionais; efeitos de rede ficam em workers via intenção durável.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D02, D08.

#### Scenario: BR-TRIGGER-OK Aceite

- **WHEN** uma função altera um lote
- **THEN** trigger registra apenas efeitos locais e retorna contagem reprodutível

#### Scenario: BR-TRIGGER-EX Exceção

- **WHEN** a integração externa está indisponível
- **THEN** manter intenção durável sem aguardar rede no trigger

### Requirement: BR-EMAIL Distinguir normalização de identidade

A plataforma SHALL cumprir a seguinte regra. Remover espaços periféricos, normalizar domínio em minúsculas, preservar local-part por padrão e original autorizado; política de equivalência por domínio explícita.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D05, D18.

#### Scenario: BR-EMAIL-OK Aceite

- **WHEN** email tem espaços periféricos e domínio em caixa alta
- **THEN** normalizar domínio e preservar local-part padrão mais original permitido

#### Scenario: BR-EMAIL-EX Exceção

- **WHEN** chaves equivalentes colidem sob política aprovada
- **THEN** rejeitar união automática e preservar ambas evidências

### Requirement: BR-RPC Fixar contrato de funções e procedures

A plataforma SHALL cumprir a seguinte regra. Versionar assinaturas SQL e DTOs explícitos; mapear erros estáveis para HTTP; mudanças incompatíveis exigem novo contrato e migração.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D02, D13.

#### Scenario: BR-RPC-OK Aceite

- **WHEN** cliente chama função pública com argumentos nomeados
- **THEN** devolver colunas e tipos publicados sem expor campos novos de tabela

#### Scenario: BR-RPC-EX Exceção

- **WHEN** a revisão altera tipo de retorno incompatível
- **THEN** exigir nova assinatura e migração dos consumidores

### Requirement: BR-RETENTION Aplicar retenção por finalidade

A plataforma SHALL cumprir a seguinte regra. Declarar finalidade, prazo, bloqueio, destino de dados e referências por categoria; expurgo mantém apenas auditoria permitida e integridade.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D16.

#### Scenario: BR-RETENTION-OK Aceite

- **WHEN** vence prazo aprovado de uma amostra sem impedimentos
- **THEN** remover dados pessoais elegíveis e manter contagem e referência permitidas

#### Scenario: BR-RETENTION-EX Exceção

- **WHEN** a entidade possui bloqueio de retenção
- **THEN** adiar expurgo e registrar motivo e próxima revisão
### Requirement: BR-TENANCY Classificar propriedade de dados

A plataforma SHALL cumprir a seguinte regra. Cada entidade, projeção, evento e fila declara global, organizacional, workspace ou compartilhado controlado, owner e operações permitidas; sem classificação não é exposta.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

Decisões ratificadas: D03.

#### Scenario: BR-TENANCY-OK Aceite

- **WHEN** catálogo inclui geografia global e duas organizações privadas
- **THEN** geografia permitida é comum e registros privados ficam segregados

#### Scenario: BR-TENANCY-EX Exceção

- **WHEN** entidade nova não tem classificação
- **THEN** recusar publicação da fachada

### Requirement: BR-PRINCIPAL Distinguir principais

A plataforma SHALL cumprir a seguinte regra. Cada operação registra principal validado de tipo humano, serviço, scheduler ou importação; atuação delegada registra ambos os sujeitos autorizados.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D03, D02.

#### Scenario: BR-PRINCIPAL-OK Aceite

- **WHEN** scheduler cria intenção com identidade de serviço e correlação
- **THEN** auditoria registra serviço real sem inventar usuário

#### Scenario: BR-PRINCIPAL-EX Exceção

- **WHEN** importação não possui identidade de execução autorizada
- **THEN** recusar mutação preservando autoria anterior

### Requirement: BR-ACCESS Definir matriz de permissão

A plataforma SHALL cumprir a seguinte regra. Cada operação de leitura, escrita, projeção e integração tem papel, escopo, recurso, decisão e teste de acesso; default é negar.

Origem `DDL-02` · requisito `DOM-B` · nível T2.

Decisões ratificadas: D03.

#### Scenario: BR-ACCESS-OK Aceite

- **WHEN** fixture testa os papéis reais em dois tenants e dados globais
- **THEN** cada operação coincide com decisão da matriz

#### Scenario: BR-ACCESS-EX Exceção

- **WHEN** papel não está cadastrado para a operação
- **THEN** negar acesso e preservar estado

### Requirement: BR-DEACTIVATE Desativar sem excluir

A plataforma SHALL cumprir a seguinte regra. Desativação mantém deleted=false, fecha período ativo e registra versão; reativação exige comando autorizado separado.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-DEACTIVATE-OK Aceite

- **WHEN** registro ativo é desativado
- **THEN** inactive não excluído, deactivated_at preenchido e versão +1

#### Scenario: BR-DEACTIVATE-EX Exceção

- **WHEN** registro excluído recebe comando de ativação
- **THEN** recusar até restauração aprovada

### Requirement: BR-PRESTATE Preservar estado histórico

A plataforma SHALL cumprir a seguinte regra. Registrar estado anterior na auditoria de exclusão; restauração sempre volta inativa, preservando ID e histórico; nenhuma reativação implícita.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04.

#### Scenario: BR-PRESTATE-OK Aceite

- **WHEN** registro originalmente inativo é excluído e restaurado
- **THEN** permanece inativo com histórico e mesma referência

#### Scenario: BR-PRESTATE-EX Exceção

- **WHEN** restauração tenta definir active=true
- **THEN** recusar transição combinada

### Requirement: BR-NATKEY Classificar unicidade por entidade

A plataforma SHALL cumprir a seguinte regra. IDs públicos nunca são reutilizados; chave natural permanente usa unicidade integral, reutilizável usa escopo explícito de registros não excluídos, inclusive inativos.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D05.

#### Scenario: BR-NATKEY-OK Aceite

- **WHEN** chave de tipo reutilizável foi liberada por exclusão
- **THEN** novo ID pode usar a chave; restauração anterior conflita enquanto ocupada

#### Scenario: BR-NATKEY-EX Exceção

- **WHEN** chave de tipo permanente pertence a excluído
- **THEN** recusar reutilização

### Requirement: BR-DEPEND Formalizar dependências de lifecycle

A plataforma SHALL cumprir a seguinte regra. Cada relação declara restrict, cascade lógico aprovado ou referência histórica preservada; padrão restrict para dependentes ativos.

Origem `DDL-02` · requisito `DOM-A` · nível T2.

Decisões ratificadas: D04, D05.

#### Scenario: BR-DEPEND-OK Aceite

- **WHEN** relação aprovada para cascata recebe exclusão
- **THEN** todos os estados mudam e são auditados na mesma unidade

#### Scenario: BR-DEPEND-EX Exceção

- **WHEN** filho ativo de relação sem cascata aprovada
- **THEN** rejeitar agregado inteiro

### Requirement: BR-PAYCLASS Separar categorias de JSON

A plataforma SHALL cumprir a seguinte regra. Registrar limites e schema por metadata, envelope público, evidência bruta e artefato; corpo bruto pode ter referência a armazenamento aprovado; validar antes de processamento custoso.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D11.

#### Scenario: BR-PAYCLASS-OK Aceite

- **WHEN** raw corpus excede limite de metadata mas cabe no seu contrato
- **THEN** armazenar como evidência e projetar DTO validado

#### Scenario: BR-PAYCLASS-EX Exceção

- **WHEN** categoria desconhecida ou limite próprio excedido
- **THEN** recusar ou quarentenar conforme catálogo sem publicar DTO

### Requirement: BR-GATEPOL Validar as chaves de promoção

A plataforma SHALL cumprir a seguinte regra. Política tem exatamente as sete chaves canônicas de projection-policy.v1 sem nulos, duplicatas ou chaves desconhecidas.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATEPOL-OK Aceite

- **WHEN** política contém as sete chaves registradas e versão/hash certos
- **THEN** ativar política

#### Scenario: BR-GATEPOL-EX Exceção

- **WHEN** sete chaves distintas incluem uma desconhecida
- **THEN** rejeitar política mantendo versão ativa

### Requirement: BR-GATEEVAL Separar candidato de promoção

A plataforma SHALL cumprir a seguinte regra. Preservar not_evaluated, failed, blocked, passed e not_applicable. Só critérios opcionais admitem not_applicable. Promover somente com sete critérios obrigatórios passed, evaluation_result=pass, evidência atual e revisão aprovada.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATEEVAL-OK Aceite

- **WHEN** sete avaliações passed e revisão aprovada para versão atual
- **THEN** permitir aplicar uma vez

#### Scenario: BR-GATEEVAL-EX Exceção

- **WHEN** um obrigatório está ausente, desatualizado, blocked, failed, not_evaluated ou recebe not_applicable
- **THEN** recusar not_applicable em obrigatório e manter candidato sem promoção nos demais casos

### Requirement: BR-FEEDBACK Contabilizar feedback elegível

A plataforma SHALL cumprir a seguinte regra. Para autoaplicação de baixo risco, contar no mínimo três usuários e dois workspaces distintos, votos ativos, sem disputa e com auditoria; outros casos vão a revisão.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18, D03.

#### Scenario: BR-FEEDBACK-OK Aceite

- **WHEN** três usuários distintos em dois workspaces contribuem no mesmo marcador baixo risco sem disputa
- **THEN** permitir autoaplicação auditada conforme política vigente

#### Scenario: BR-FEEDBACK-EX Exceção

- **WHEN** três votos são de um único usuário ou workspace
- **THEN** não autoaplicar e indicar quórum insuficiente

### Requirement: BR-DISPUTE Tratar disputa e revogação

A plataforma SHALL cumprir a seguinte regra. Disputa ativa bloqueia autoaplicação; mudança de elegibilidade invalida revisão pendente e abre reavaliação de marcador publicado, sem apagar histórico.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-DISPUTE-OK Aceite

- **WHEN** voto elegível é retirado após publicação
- **THEN** recalcular agregado e registrar reavaliação versionada

#### Scenario: BR-DISPUTE-EX Exceção

- **WHEN** existe disputa ativa na hora da aplicação
- **THEN** bloquear autoaplicação mesmo com quórum

### Requirement: BR-EXTRACT Limitar extração por provider

A plataforma SHALL cumprir a seguinte regra. Extratores versionados declaram classes, limites de profundidade, volume, tempo e evidência de origem; batch com falha parcial permanece incompleto.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D18, D11.

#### Scenario: BR-EXTRACT-OK Aceite

- **WHEN** lote dentro do contrato produz mapeamentos determinísticos
- **THEN** persistir versão e resultados reproduzíveis

#### Scenario: BR-EXTRACT-EX Exceção

- **WHEN** um item excede orçamento de extração
- **THEN** isolar item com motivo e manter pendências

### Requirement: BR-PROJREAD Controlar leitura da projeção

A plataforma SHALL cumprir a seguinte regra. Projeção expõe apenas linhas e atributos do escopo autorizado, watermark e idade; acesso direto não compõe o contrato público.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D12, D03.

#### Scenario: BR-PROJREAD-OK Aceite

- **WHEN** refresh mantém linhas de dois tenants e o gateway consulta um deles
- **THEN** retornar somente sua projeção com watermark

#### Scenario: BR-PROJREAD-EX Exceção

- **WHEN** watermark excede SLA definido
- **THEN** indicar defasagem ou indisponibilidade conforme contrato, nunca declarar atualidade

### Requirement: BR-RETENTIONCLASS Catalogar retenção por finalidade

A plataforma SHALL cumprir a seguinte regra. Cada categoria tem owner, finalidade, prazo aprovado, bloqueios, destino e evidência; prazo ausente bloqueia expurgo e não declara conformidade.

Origem `DDL-02` · requisito `DOM-D` · nível T2.

Decisões ratificadas: D16.

#### Scenario: BR-RETENTIONCLASS-OK Aceite

- **WHEN** prazo de teste venceu sem bloqueio e referências foram reconciliadas
- **THEN** executar expurgo autorizado com contagem

#### Scenario: BR-RETENTIONCLASS-EX Exceção

- **WHEN** legal hold ou prazo ausente
- **THEN** manter registro e escalar decisão

### Requirement: BR-GATECORPUS Comprovar corpus representativo

A plataforma SHALL cumprir a seguinte regra. Gate representative_corpus_observed exige amostras versionadas e critérios de cobertura por classe/provider; ausência de amostra não aprova.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATECORPUS-OK Aceite

- **WHEN** candidato tem amostra representativa e evidência ligada à versão
- **THEN** marcar gate passed em revisão

#### Scenario: BR-GATECORPUS-EX Exceção

- **WHEN** amostra não cobre classe declarada
- **THEN** manter gate não aprovado

### Requirement: BR-GATESEM Comprovar aprovação semântica

A plataforma SHALL cumprir a seguinte regra. Gate matrix_leadfinder_semantic_approval exige decisão de Matrix sobre evidência e aprovação do owner LeadFinder para a mesma versão.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATESEM-OK Aceite

- **WHEN** ambos registram decisão favorável vinculada ao artefato
- **THEN** marcar passed

#### Scenario: BR-GATESEM-EX Exceção

- **WHEN** owner não aprovou a versão atual
- **THEN** bloquear promoção

### Requirement: BR-GATESTABLE Comprovar estabilidade ou particularidade

A plataforma SHALL cumprir a seguinte regra. Gate stable_or_intentionally_provider_specific exige evidência de estabilidade entre amostras ou escopo explícito do provider.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATESTABLE-OK Aceite

- **WHEN** campo específico tem provider, razão e versão declarados
- **THEN** avaliar favoravelmente nesse escopo

#### Scenario: BR-GATESTABLE-EX Exceção

- **WHEN** campo variável sem contrato ou escopo
- **THEN** marcar não aprovado

### Requirement: BR-GATEREL Demonstrar necessidade relacional

A plataforma SHALL cumprir a seguinte regra. Gate query_join_filter_sort_unique_fk_rls_postgis_or_constraint_need exige caso de consulta ou integridade documentado que justifique projeção relacional.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATEREL-OK Aceite

- **WHEN** consulta de referência requer FK ou filtro recorrente com evidência
- **THEN** registrar justificativa e passed após revisão

#### Scenario: BR-GATEREL-EX Exceção

- **WHEN** projeção proposta sem necessidade demonstrada
- **THEN** manter JSONB e gate não aprovado

### Requirement: BR-GATECAST Comprovar conversão segura

A plataforma SHALL cumprir a seguinte regra. Gate safe_cast_or_coercion_exists exige regra versionada, fixtures válidas e inválidas e tratamento explícito sem perda não aprovada.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATECAST-OK Aceite

- **WHEN** conversor preserva valores representativos no tipo canônico
- **THEN** marcar passed com prova

#### Scenario: BR-GATECAST-EX Exceção

- **WHEN** valor inválido é convertido silenciosamente
- **THEN** reprovar gate

### Requirement: BR-GATELINE Comprovar linhagem durável

A plataforma SHALL cumprir a seguinte regra. Gate durable_lineage_to_raw_json exige referência ao registro de origem e versão/hash e política de retenção compatível.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18.

#### Scenario: BR-GATELINE-OK Aceite

- **WHEN** DTO aponta para evidência recuperável ou referência preservada autorizada
- **THEN** aprovar linhagem

#### Scenario: BR-GATELINE-EX Exceção

- **WHEN** origem publicada não pode ser identificada
- **THEN** bloquear promoção

### Requirement: BR-GATEPII Classificar privacidade

A plataforma SHALL cumprir a seguinte regra. Gate privacy_pii_classified exige categoria, finalidade, acesso e política de retenção aprovados antes da projeção.

Origem `DDL-02` · requisito `DOM-C` · nível T2.

Decisões ratificadas: D18, D16.

#### Scenario: BR-GATEPII-OK Aceite

- **WHEN** campo classificado possui acesso e finalidade definidos
- **THEN** aprovar gate com evidência

#### Scenario: BR-GATEPII-EX Exceção

- **WHEN** classificação ausente ou contraditória
- **THEN** manter candidato sem publicação
