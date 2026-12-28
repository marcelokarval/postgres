# FastAPI, mocks e clientes gerados

## Purpose

Estabelecer critérios verificáveis para fastapi, mocks e clientes gerados na plataforma PostgreSQL 18 Karval.

## ADDED Requirements

### Requirement: API-A Contrato estável

A plataforma SHALL definir createItem, listItems, getItem e getOperation com IDs estáveis, erros tipados e paginação.

#### Scenario: API-A Aceite

- **WHEN** uma especificação aprovada gera openapi.json
- **THEN** POST /v1/items retorna 201 com public_ref e a listagem permite continuar por cursor

#### Scenario: API-A Exceção

- **WHEN** uma nova versão remove campo obrigatório ou altera operationId sem versão compatível
- **THEN** a CI falha e identifica a operação

### Requirement: API-B Mock e runtime

A plataforma SHALL usar os mesmos routers e modelos para fixture e gateway real.

#### Scenario: API-B Aceite

- **WHEN** o frontend usa o cliente contra os dois destinos
- **THEN** sucesso, vazio, paginação e conflito obedecem aos mesmos schemas e códigos

#### Scenario: API-B Exceção

- **WHEN** a configuração de produção solicita mock
- **THEN** o processo recusa iniciar

### Requirement: API-C SDKs reproduzíveis

A plataforma SHALL derivar clientes Python, TypeScript e Dart de uma única especificação aprovada.

#### Scenario: API-C Aceite

- **WHEN** duas execuções usam o mesmo snapshot e versões fixadas
- **THEN** os SDKs compilam e fazem uma consulta com cursor sem alterações manuais

#### Scenario: API-C Exceção

- **WHEN** um gerador quebra a referência pública ou o formato de erro
- **THEN** a suíte indica cliente, operação e campo

### Requirement: BR-ROUTES Estabilizar operações v1

A plataforma SHALL cumprir a seguinte regra. Publicar operações v1 com IDs estáveis, schemas, status, exemplos de criação, leitura, listagem e operação longa; bloquear quebra incompatível.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D13, D01.

#### Scenario: BR-ROUTES-OK Aceite

- **WHEN** POST /v1/items cria e GET /v1/items/{public_ref} consulta
- **THEN** createItem devolve 201 e getItem retorna o mesmo public_ref com 200

#### Scenario: BR-ROUTES-EX Exceção

- **WHEN** um diff elimina campo obrigatório ou troca operationId
- **THEN** reprovar publicação incompatível

### Requirement: BR-PAGE Paginar com ordenação total

A plataforma SHALL cumprir a seguinte regra. Cursor opaco vinculado a ordenação total, filtro, escopo e versão; paginação de leitura atual explicita que alterações concorrentes podem mudar o conjunto.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-PAGE-OK Aceite

- **WHEN** listItems recebe filtro, limite e cursor válidos
- **THEN** ordenar por created_at e id, responder next_cursor e fim nulo, conforme leitura atual

#### Scenario: BR-PAGE-EX Exceção

- **WHEN** cursor pertence a outro filtro, ordenação ou escopo
- **THEN** recusar com 422 sem misturar resultados

### Requirement: BR-IDEM Definir identidade de comando

A plataforma SHALL cumprir a seguinte regra. Escopo de chave inclui principal autorizado, tenant/workspace e operação; alvo faz parte da intenção; comparar intenção canonicalizada, persistir resultado atômico e revalidar acesso no replay.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D06, D13.

#### Scenario: BR-IDEM-OK Aceite

- **WHEN** mesmo principal autorizado repete operação no mesmo escopo com chave e intenção idênticas
- **THEN** reproduzir resultado confirmado sem mutação adicional

#### Scenario: BR-IDEM-EX Exceção

- **WHEN** mesma identidade de chave com alvo ou corpo divergente
- **THEN** retornar 409 e preservar ambos estados

### Requirement: BR-ERROR Padronizar erros HTTP

A plataforma SHALL cumprir a seguinte regra. Mapear erros conhecidos a 401/403/404/409/422/429/503 e 500 sanitizado para inesperados; envelope público uniforme com code, message e request_id.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-ERROR-OK Aceite

- **WHEN** uma constraint pública mapeada gera SQLSTATE 23505
- **THEN** devolver 409 com code, message e request_id públicos

#### Scenario: BR-ERROR-EX Exceção

- **WHEN** ocorre erro interno sem mapeamento
- **THEN** devolver 500 sanitizado sem SQL ou detalhes internos

### Requirement: BR-ASYNC Expor operações longas

A plataforma SHALL cumprir a seguinte regra. Wave 2A publica 202 simulado e contrato consultável; 202 real exige intenção e despacho duráveis confirmados na integração Wave 2B após Wave 3.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D01, D08.

#### Scenario: BR-ASYNC-OK Aceite

- **WHEN** mock de 2A simula enrich e integração de 2B confirma pedido real com jobs
- **THEN** ambos expõem 202 e Location por contrato; real só após commit durável

#### Scenario: BR-ASYNC-EX Exceção

- **WHEN** jobs obrigatórios indisponíveis no runtime real
- **THEN** responder 503 sem inventar operação confirmada

### Requirement: BR-AUTH Validar identidade antes do gateway

A plataforma SHALL cumprir a seguinte regra. Validar principal, organização, workspace, papel e permissão de endpoint antes do gateway; RLS e transições persistentes continuam no banco.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D03, D02.

#### Scenario: BR-AUTH-OK Aceite

- **WHEN** a identidade possui permissão de comando
- **THEN** derivar contexto de claims validadas e propagar request_id

#### Scenario: BR-AUTH-EX Exceção

- **WHEN** falta identidade válida ou falta permissão de endpoint
- **THEN** retornar respectivamente 401 ou 403 sem executar SQL de negócio

### Requirement: BR-UOW Controlar unidade transacional

A plataforma SHALL cumprir a seguinte regra. Serviço possui unidade transacional: contexto e comando na mesma conexão, commit antes da resposta, rollback e limpeza em erro; commit incerto exige replay por identidade.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D02, D06.

#### Scenario: BR-UOW-OK Aceite

- **WHEN** conexão do pool executa contexto e comando
- **THEN** confirmar antes de resposta e limpar contexto na reutilização

#### Scenario: BR-UOW-EX Exceção

- **WHEN** cancelamento antes de commit ou perda de confirmação durante commit
- **THEN** rollback quando conhecido, reconciliação por identidade quando resultado incerto

### Requirement: BR-MOCK Isolar cenários de frontend

A plataforma SHALL cumprir a seguinte regra. Mock e real compartilham routers, modelos e contratos; fixtures isoladas por sessão, reset restrito e produção recusa mock.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D01, D13.

#### Scenario: BR-MOCK-OK Aceite

- **WHEN** duas sessões usam fixtures com seed idêntico
- **THEN** alterações e reset de uma não interferem na outra

#### Scenario: BR-MOCK-EX Exceção

- **WHEN** o modo produção recebe configuração de mock
- **THEN** abortar inicialização sem montar rotas simuladas

### Requirement: BR-PARITY Preservar semântica de resposta

A plataforma SHALL cumprir a seguinte regra. Executar mesmas sequências contratuais e comparar status, schemas e efeitos observáveis; normalizar somente identidade e relógio conforme contrato.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D13, D02.

#### Scenario: BR-PARITY-OK Aceite

- **WHEN** a mesma sequência de criação, vazio e paginação roda em mock e PG18
- **THEN** comparar código, campos e efeitos observáveis normalizando IDs e relógio

#### Scenario: BR-PARITY-EX Exceção

- **WHEN** mock de atraso, timeout ou erro produz envelope divergente
- **THEN** falhar suíte informando cenário e campo

### Requirement: BR-MODULE Separar transporte e persistência

A plataforma SHALL cumprir a seguinte regra. Routers coordenam contrato, serviço e gateway injetável; invariantes persistentes ficam no SQL; startup não aplica DDL.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D02, D13.

#### Scenario: BR-MODULE-OK Aceite

- **WHEN** o router recebe gateway substituível por dependência
- **THEN** o mesmo serviço opera em ambos sem duplicar modelos públicos

#### Scenario: BR-MODULE-EX Exceção

- **WHEN** um adapter tenta aplicar DDL no startup
- **THEN** reprovar o teste de fronteira e delegar ao instalador

### Requirement: BR-PYSDK Gerar cliente Python tipado

A plataforma SHALL cumprir a seguinte regra. Gerar Python tipado do snapshot; preservar UUID, prefixo, fuso, nullabilidade e erros com request_id.

Origem `API-01` · requisito `API-C` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-PYSDK-OK Aceite

- **WHEN** o cliente gerado desserializa public_ref e timestamp
- **THEN** preservar prefixo, UUID e fuso no round-trip

#### Scenario: BR-PYSDK-EX Exceção

- **WHEN** o servidor devolve 422
- **THEN** expor problema tipado com campos e request_id

### Requirement: BR-TSSDK Gerar cliente TypeScript

A plataforma SHALL cumprir a seguinte regra. Gerar TypeScript strict do snapshot; paginação por next_cursor sem cast manual e sem duplicar regras de domínio.

Origem `API-01` · requisito `API-C` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-TSSDK-OK Aceite

- **WHEN** o consumidor compila com strict e segue next_cursor
- **THEN** obter página seguinte sem cast manual

#### Scenario: BR-TSSDK-EX Exceção

- **WHEN** o contrato omite campo obrigatório
- **THEN** falhar compilação ou verificação de contrato

### Requirement: BR-DARTSDK Gerar cliente Dart

A plataforma SHALL cumprir a seguinte regra. Gerar Dart do snapshot; preservar campos opcionais, status e tipos; versão desconhecida requer tratamento explícito.

Origem `API-01` · requisito `API-C` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-DARTSDK-OK Aceite

- **WHEN** analyzer e teste de getOperation usam o mesmo snapshot
- **THEN** preservar campos opcionais e status terminal

#### Scenario: BR-DARTSDK-EX Exceção

- **WHEN** uma enumeração não é suportada
- **THEN** sinalizar erro de contrato identificável sem inventar sucesso

### Requirement: BR-GEN Reproduzir geração dos três SDKs

A plataforma SHALL cumprir a seguinte regra. Fixar versões e entradas dos geradores, comparar saída normalizada; compilar e testar os três SDKs em mock e no gate real separado.

Origem `API-01` · requisito `API-C` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-GEN-OK Aceite

- **WHEN** duas builds usam pins e snapshot iguais
- **THEN** comparar árvore gerada normalizada e executar smoke mock e real por cliente

#### Scenario: BR-GEN-EX Exceção

- **WHEN** um arquivo foi corrigido à mão
- **THEN** detectar drift e bloquear publicação

### Requirement: BR-STREAM Retomar stream HTTP

A plataforma SHALL cumprir a seguinte regra. SSE de referência usa cursor versionado, replay autorizado, dedupe e ressincronização documentada quando retenção expira.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D07, D13.

#### Scenario: BR-STREAM-OK Aceite

- **WHEN** cliente SSE autorizado reconecta com Last-Event-ID válido
- **THEN** retomar posição versionada reconciliando pendências e deduplicando evento

#### Scenario: BR-STREAM-EX Exceção

- **WHEN** cursor fora da retenção
- **THEN** retornar necessidade documentada de snapshot e checkpoint sem abrir stream inconsistente

### Requirement: BR-LIMIT Limitar taxa por escopo

A plataforma SHALL cumprir a seguinte regra. Definir cota por escopo e endpoint, compartilhada entre réplicas; excesso retorna 429 e Retry-After sem mutação; valores por perfil.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D13, D03.

#### Scenario: BR-LIMIT-OK Aceite

- **WHEN** o cliente atinge exatamente a cota do perfil
- **THEN** processar até o limite sem consumir cota de outro tenant

#### Scenario: BR-LIMIT-EX Exceção

- **WHEN** chega nova operação antes da renovação
- **THEN** responder 429 com Retry-After sem executar comando
### Requirement: BR-KEYRACE Serializar repetição de comando

A plataforma SHALL cumprir a seguinte regra. Unicidade por escopo, principal, operação e chave, com alvo no conteúdo canônico; concorrentes consultam resultado confirmado ou retornam conflito de intenção; nenhuma execução duplicada.

Origem `API-01` · requisito `API-A` · nível T2.

Decisões ratificadas: D06.

#### Scenario: BR-KEYRACE-OK Aceite

- **WHEN** duas requisições equivalentes concorrem e primeira confirma
- **THEN** uma mutação e ambas observam resultado persistido

#### Scenario: BR-KEYRACE-EX Exceção

- **WHEN** primeira reverte antes de confirmar
- **THEN** chave não consome sucesso; próxima pode executar

### Requirement: BR-KEYTTL Reger identidade após retenção

A plataforma SHALL cumprir a seguinte regra. Prazo de chave e contrato de reapresentação são explícitos por operação; não expirar se pendência ou efeito incerto; manter referência durável para operações irreversíveis.

Origem `API-01` · requisito `API-A` · nível T2.

Decisões ratificadas: D06, D16.

#### Scenario: BR-KEYTTL-OK Aceite

- **WHEN** prazo vence e operação reversível está terminal
- **THEN** seguir política documentada de chave expirada sem prometer replay

#### Scenario: BR-KEYTTL-EX Exceção

- **WHEN** prazo vence com efeito desconhecido
- **THEN** preservar chave e exigir reconciliação

### Requirement: BR-LOSTCOMMIT Resolver confirmação incerta

A plataforma SHALL cumprir a seguinte regra. Se resposta ou conexão se perde durante commit, não declarar rollback confirmado; consultar resultado pela identidade com autorização e reconciliar antes de repetir.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D06, D02.

#### Scenario: BR-LOSTCOMMIT-OK Aceite

- **WHEN** commit ocorreu e resposta se perdeu
- **THEN** replay reproduz resultado original sem nova mutação

#### Scenario: BR-LOSTCOMMIT-EX Exceção

- **WHEN** estado não pode ser confirmado
- **THEN** sinalizar indisponibilidade e preservar intenção para consulta

### Requirement: BR-COMPONENTS Compor contratos reutilizáveis

A plataforma SHALL cumprir a seguinte regra. Catalogar primitives PublicRef, Version, RequestContext interno; compounds Lifecycle, CursorPage, Error, AuditMetadata, Operation e EventEnvelope; enriquecidos compõem schemas de domínio sem alterar base.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D13.

#### Scenario: BR-COMPONENTS-OK Aceite

- **WHEN** dois módulos usam paginação e erro
- **THEN** OpenAPI reutiliza schemas e SDKs preservam tipos

#### Scenario: BR-COMPONENTS-EX Exceção

- **WHEN** módulo altera semântica de componente compartilhado
- **THEN** reprovar diff ou versionar contrato

### Requirement: BR-APISTAGE Separar aceite contratual e integrado

A plataforma SHALL cumprir a seguinte regra. Wave 2A entrega mock, snapshot e SDKs sem depender de jobs reais; Wave 3 entrega transporte; Wave 2B comprova chamadas reais e encerra change API após ambas.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D01.

#### Scenario: BR-APISTAGE-OK Aceite

- **WHEN** frontend usa mock antes de workers existirem
- **THEN** contratos e SDKs elegíveis passam e tasks de integração permanecem abertas

#### Scenario: BR-APISTAGE-EX Exceção

- **WHEN** mock responde 202 mas job real não está disponível
- **THEN** runtime não declara 202 confirmado nem arquiva mudança

### Requirement: BR-SSECONTRACT Versionar protocolo SSE

A plataforma SHALL cumprir a seguinte regra. Documentar IDs, tipos, cursor, fluxo de resync e erros em contrato suplementar versionado; OpenAPI descreve entrada e resposta HTTP.

Origem `API-01` · requisito `API-B` · nível T0.

Decisões ratificadas: D07, D13.

#### Scenario: BR-SSECONTRACT-OK Aceite

- **WHEN** cliente gerado consulta snapshot e stream documentado
- **THEN** replay e dedupe coincidem com fixtures autorizadas

#### Scenario: BR-SSECONTRACT-EX Exceção

- **WHEN** protocolo de evento muda de modo incompatível
- **THEN** exigir versão e adaptador, não alterar silenciosamente

### Requirement: BR-EXISTENCE Distinguir estados observáveis de existência

A plataforma SHALL cumprir a seguinte regra. Cada contrato de leitura declara existência autorizada, ausência confirmada e estado desconhecido; lista vazia confirmada não equivale a falha de consulta, campo omitido não equivale automaticamente a null e nenhum estado desconhecido é convertido em ausência.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D02, D09, D13.

#### Scenario: BR-EXISTENCE-OK Aceite

- **WHEN** getItem encontra registro visível ou listItems conclui consulta sem resultados
- **THEN** retornar respectivamente 200 com recurso ou 200 com lista vazia e next_cursor nulo

#### Scenario: BR-EXISTENCE-EX Exceção

- **WHEN** a consulta não pode determinar o resultado por indisponibilidade
- **THEN** retornar erro tipado 503, sem afirmar ausência nem devolver lista vazia bem-sucedida

### Requirement: BR-EXISTSCOPE Restringir observação ao escopo autorizado

A plataforma SHALL cumprir a seguinte regra. Classificar escopo global, organização, workspace e compartilhamento controlado por contrato; derivar principal e escopo de claims validadas e negar por padrão. Uma referência inexistente e uma não visível ao principal produzem a mesma resposta pública 404, sem detalhes ou metadados que revelem existência em outro escopo.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D02, D03, D13.

#### Scenario: BR-EXISTSCOPE-OK Aceite

- **WHEN** principal autorizado consulta item de seu workspace ou compartilhado com concessão válida
- **THEN** devolver somente o recurso visível nesse escopo

#### Scenario: BR-EXISTSCOPE-EX Exceção

- **WHEN** principal consulta referência inexistente ou pertencente a workspace sem concessão
- **THEN** devolver envelope e status 404 equivalentes sem revelar qual dos casos ocorreu

### Requirement: BR-EXISTLIFE Preservar ciclo e relações nas consultas

A plataforma SHALL cumprir a seguinte regra. Contratos de existência e fixtures declaram visibilidade de ativo, inativo, excluído e restaurado, bem como vínculos autorizados, ausentes ou desconhecidos; restauração retorna inativo e ativação exige comando separado. Referências não são reutilizadas e relações nunca revelam recurso não autorizado.

Origem `API-01` · requisito `API-B` · nível T2.

Decisões ratificadas: D03, D04, D05, D13.

#### Scenario: BR-EXISTLIFE-OK Aceite

- **WHEN** item excluído é restaurado com autorização e suas relações visíveis são consultadas
- **THEN** item retorna inativo e relações seguem política declarada sem ativação implícita

#### Scenario: BR-EXISTLIFE-EX Exceção

- **WHEN** relação aponta para recurso sem acesso ou sua consulta falha
- **THEN** aplicar política pública de não divulgação ou erro tipado para estado desconhecido, sem inventar relação ausente

### Requirement: BR-FIXTURECAT Catalogar fixtures determinísticas e cenários

A plataforma SHALL cumprir a seguinte regra. Compor fixtures reutilizáveis por contrato, estado, escopo e relação, com seed e relógio controlados, isolamento por sessão e manifesto versionado que identifica cenário, perfil, volume, pré-condições, operação e resultado esperado; não incluir dados reais nem tratar volume sintético como prova de desempenho.

Origem `API-01` · requisito `API-B` · nível T0.

Decisões ratificadas: D01, D03, D13, D15.

#### Scenario: BR-FIXTURECAT-OK Aceite

- **WHEN** duas sessões independentes executam mesmo perfil, seed e cenário
- **THEN** produzir dados e resultados reproduzíveis conforme manifesto sem compartilhar mutações

#### Scenario: BR-FIXTURECAT-EX Exceção

- **WHEN** manifesto referencia cenário inexistente, fixture inválida ou relação inconsistente
- **THEN** falhar antes do teste com identificação de cenário e campo

### Requirement: BR-PYDVALID Validar contratos com Pydantic v2

A plataforma SHALL cumprir a seguinte regra. Usar modelos Pydantic v2 componíveis para entrada, saída e fixtures; declarar campos obrigatórios, opcionais, nullabilidade e limites explicitamente, validar exemplos e serialização e exportar snapshot OpenAPI determinístico aprovado. Invariantes persistentes permanecem no PostgreSQL.

Origem `API-01` · requisito `API-A` · nível T0.

Decisões ratificadas: D02, D13.

#### Scenario: BR-PYDVALID-OK Aceite

- **WHEN** exemplo válido de entrada ou resposta é validado e serializado
- **THEN** respeitar presença, nullabilidade e formatos declarados e refletir o schema no snapshot

#### Scenario: BR-PYDVALID-EX Exceção

- **WHEN** fixture omite campo obrigatório ou usa null em campo não anulável
- **THEN** falhar validação com caminho do campo antes da geração dos SDKs

### Requirement: BR-SDKDRIFT Automatizar geração e detectar divergências

A plataforma SHALL cumprir a seguinte regra. Automatizar geração Python, TypeScript e Dart a partir do mesmo snapshot aprovado com ferramentas, versões, configuração e comandos fixados; comparar saída regenerada normalizada, compilar e testar estados de existência e erros por cliente. Wave 2A prova mock e Wave 2B prova integração real antes do encerramento.

Origem `API-01` · requisito `API-C` · nível T0.

Decisões ratificadas: D01, D02, D13.

#### Scenario: BR-SDKDRIFT-OK Aceite

- **WHEN** CI regenera os três clientes a partir do snapshot aprovado e executa cenários de existência no mock
- **THEN** não haver drift e cada cliente preservar vazio, ausência, erro tipado e campos anuláveis

#### Scenario: BR-SDKDRIFT-EX Exceção

- **WHEN** snapshot, configuração ou saída gerada diverge sem atualização aprovada
- **THEN** falhar CI identificando artefato e diferença antes da publicação
