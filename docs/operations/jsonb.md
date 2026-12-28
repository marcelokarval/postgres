# Candidato de contratos JSONB e telefone

<!-- impact: ddl lab -->

O candidato em `database/candidates/jsonb/0013_jsonb.sql` é isolado e depende dos helpers base 0006 e 0007. Não integra o instalador nem altera contratos existentes; `base.normalize_phone(text)` mantém o comportamento legado, inclusive a hipótese de EUA. Novos callers podem optar por `base.normalize_phone_v1(text, text, text)`: informe BR, US ou ES para número nacional; internacional requer `+` e 8 a 15 dígitos, com primeiro dígito não zero. A extensão é argumento separado, de 1 a 10 dígitos. Formato inválido ou região nacional ausente/desconhecida retorna SQL NULL. O retorno é JSONB com `version`, `e164` e `extension`. É validação conservadora de formato, não prova de atribuição, abrangência completa de planos nacionais ou retenção do original. O caller deve preservar a entrada autorizada sob sua política de retenção.

`base.jsonb_contract_v1` exige objeto e mapa de campos obrigatórios para tipos JSON explícitos; permite campos adicionais. Conta bytes da serialização `jsonb::text` na codificação do banco (UTF-8 para o contrato), e profundidade com a mesma semântica de `base.jsonb_max_depth`, interrompendo a travessia ao ultrapassar o limite: escalar e coleção vazia têm profundidade 1. Os limites padrão são 65536 bytes e 10 níveis; limites de bruto exigem contrato específico. Não implementa JSON Schema, hash, registro imutável ou quarentena, nem substitui `jsonb_is_safe` e sua verificação heurística de strings.

`base.promotion_gates_v1` valida exatamente sete chaves canônicas distintas, cada uma obrigatória. Não avalia evidências, aprovação, versão do candidato ou promoção. Esses mecanismos e a integração com tabelas existentes permanecem pendentes.

Execute da raiz: `node packages/karval-pglite/jsonb-candidate.mjs`. O ensaio PGlite exercita casos positivos, negativos e fronteiras em transação revertida; é evidência local de laboratório, não paridade PostgreSQL 18 nem aceite T2.
