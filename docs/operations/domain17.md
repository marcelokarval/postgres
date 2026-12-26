<!-- impact: ddl governance -->
# Prova isolada DOM-A e DOM-B no PostgreSQL 18

Este roteiro prepara uma prova T2 dos cenários de [DOM-A e DOM-B](../../openspec/changes/enforce-domain-invariants/specs/domain-invariants/spec.md), sem declarar sua execução ou aceite. Execute somente em cluster PostgreSQL 18 **descartável e exclusivo**, provisionado pelo CI, com banco vazio, `psql` e acesso de superusuário. O teste cria papéis, schemas, funções e dados e faz commits; descarte o cluster inteiro após a execução, inclusive em caso de erro. Não aponte para banco, serviço ou cluster compartilhado. O sinalizador é uma confirmação explícita, não uma verificação de isolamento.

Na raiz do checkout exato a testar, com conexão de `psql` configurada pelo job para esse cluster e sem imprimir credenciais:

```sh
psql -X -v ON_ERROR_STOP=1 -v domain17_disposable=yes -f database/tests/domain17/proof.sql
```

O comando falha para versões diferentes de 18, usuário sem superpoder, ausência de confirmação ou colisões dos objetos/papéis candidatos. Execute uma única vez por cluster novo. O job deve falhar se `psql` retornar código não zero. Preserve log sanitizado, commit exato, versão do servidor, ambiente e digest da imagem efetivamente utilizada; os marcadores `PASS` aparecem somente após as asserções correspondentes. O coordenador deve executar no CI com imagem PG18 fixada por digest, revisar o resultado e registrar evidência e pareceres independentes conforme a governança; este roteiro não muda progresso.

DOM-A carrega `base/0004_public_id.sql` e o candidato `0011_identity.sql`, executando as asserções existentes: A cria, B atualiza, criador permanece A, último ator B e versão 2; conflitos de versão e prefixo inativo retornam erros nomeados. Também verifica identidade ausente e rollback. O candidato confia em um adaptador para fornecer o ator e não é uma política de autenticação nem a DDL instalada automaticamente em produção.

DOM-B carrega o candidato `0014_pool.sql` e seu teste existente: mesma sessão, contextos A e B após commit e rollback, papéis adapter/writer/reader, ausência de contexto, tentativa de troca e forja de GUC, acesso a tabelas privadas e RLS. A asserção adicional lê auditoria por função de teste sob o owner `NOBYPASSRLS`, sem filtro explícito, para testar a política `FORCE RLS` e atribuição separada A/B; o caso de B revertido já é verificado pelo teste existente. Os papéis são exercitados por `SET LOCAL ROLE` pelo instalador; não há prova de autenticação de rede nem de integração com gateway real. A inicialização pressupõe autenticação externa pelo adaptador confiável. Ambos os candidatos são laboratórios isolados, não migrações instaladas nem cobertura de todas as regras DOM-A/DOM-B.

A investigação adicional de DOM-C e DOM-D, com PostGIS opcional e limites explícitos, está em [domain18](domain18.md).
