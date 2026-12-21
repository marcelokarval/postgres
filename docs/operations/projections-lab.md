<!-- impact: ddl -->
# Laboratório isolado de projeções: investigação T1

Este laboratório executa os arquivos reais de `base` (contexto, IDs e auditoria) os arquivos experimentais LFG `0005` e `0006` e uma migração candidata em uma instância PGlite em memória, sem DSN, serviços, providers, dados externos ou persistência. Não instala os candidatos no pacote DDL nem certifica DOM-D. Os dados e identificadores são sintéticos. Ao encerrar, a instância é descartada. PGlite não comprova paridade com PostgreSQL 18 ou concorrência real.

Na raiz do repositório, com Node e Python disponíveis:

```bash
cd packages/karval-pglite
npm ci --ignore-scripts --no-audit --no-fund
cd ../..
python3 scripts/test-projections-lab.py
```

A instalação precisa de cache npm ou acesso ao registro. O runner retorna código não zero se uma asserção ou carregamento do DDL falhar; não aceita conexão externa. Ele relata apenas contagens/estado e não imprime payloads. O `EXPLAIN` usa a consulta por candidato ordenada por gate, com `enable_seqscan=off`, para demonstrar elegibilidade de um índice; não mede latência nem prova escolha em produção.

## Resultados reproduzidos

- Reaplicar os seeds `0005` e `0006` mantém as contagens de grupos, candidatos, avaliações e revisões; versões e timestamps podem mudar. Isso não testa reprocessamento operacional de itens.
- O seed cria sete avaliações obrigatórias; `not_applicable` em uma obrigatória viola o check. Sete estados `passed`/`pass` geram a agregação esperada.
- **Falha observada:** ao apagar uma avaliação e aprovar as seis restantes, a view `v_projection_candidate_gate_status` retorna `all_required_gates_passed=true`. Uma revisão com o booleano informado como verdadeiro aparece em `v_approved_projection_candidates`. A contagem precisa ser validada contra as sete chaves canônicas, com evidência e revisão da versão atual, em todos os caminhos de escrita. O teste reproduz primeiro a lacuna no DDL existente e depois aplica duas vezes `database/candidates/projections/0008_seven_gate_status.sql`: a view deixa de aprovar seis gates, chave desconhecida ou gate bloqueado e aceita sete chaves canônicas passed/pass. O candidato mantém as colunas/tipos da view. Ainda não integra o instalador nem autoriza promoção.
- `audit.record_log` registra ator, tenant e correlação do contexto; rollback remove o registro da mesma transação. O JSON de mudanças aceita um valor privado sintético: minimização por finalidade não é imposta por essa função. Registro sanitizado de falha fora da transação e política de retenção não foram implementados ou comprovados aqui.
- O índice de consulta das avaliações é elegível no plano forçado; escolha real de plano, escala, custo de escrita, busca textual/vetorial e recall seguem sem prova.

## Integração do candidato

O arquivo candidato substitui somente a view de agregação, sem alterar SQL histórico com hash fixado. A integração requer revisão e registro de uma nova migração no manifesto `database/ddl/manifest.json`, incluindo hash, dependências e testes do instalador; não há instalação automática neste laboratório. A correção só restringe a view e sua consumidora de aprovados. Não impede escrita direta em revisões, não valida evidência atual, revisão vinculada à versão ou os demais caminhos de promoção. Uma revisão histórica aprovada pode voltar a aparecer quando os sete gates retornam a passed, sem nova aprovação. Promoção durável e revogação não foram validadas. Essas lacunas permanecem abertas.

## Limites e próximos passos

`0007` depende de PostGIS, indisponível neste perfil PGlite: SystemArea, coordenadas, SRID 4326, geometria inválida, preservação da última versão válida e planos espaciais permanecem **não verificados**. Executar DDL real e cenários válidos/inválidos em PG18 descartável com PostGIS, sem substituir tipos ou funções espaciais por doubles.

Reprocessamento por item, execução concorrente, deduplicação entre runs e preservação de origem requerem instalação integral das dependências reais SourceHub/Matrix/LeadFinder/LFG e testes transacionais em PG18. A inspeção em [domain-projections.md](domain-projections.md) não comprova identidade entre execuções: os resultados são únicos por run/candidato e os grupos por resultado. Os comandos de materialização e promoção também precisam ser testados repetidos e sob concorrência, inclusive eventos e retomada parcial.

Retenção, legal hold, referências, expurgo e trilha sanitizada de falhas dependem de política e implementação específicas; sem prazo aprovado e evidência não se deve expurgar nem alegar conformidade. Testar RLS, papéis, watermark e SLA em PostgreSQL real antes de publicar projeções. Este laboratório não altera `tasks.md`, não substitui as provas T2 de 4.3 e não transforma módulos skeleton em funcionais.
