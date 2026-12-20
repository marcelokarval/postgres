# ADR 0003 — Extensões e camadas DDL

Estado aceito para a separação das camadas. Responsável pela manutenção é Infraestrutura para imagem e Banco de dados para DDL. Consulte o [pacote base](../../../database/ddl/base/README.md), a [RC1](../../releases/18.0.0.001-karval-pure-rc1.md) e as [decisões ratificadas](../../../openspec/coverage/decisions.md).

## Decisão

A imagem fornece PostgreSQL e binários e arquivos de controle das extensões compiladas. A ativação com `CREATE EXTENSION` ocorre por base de dados e é de responsabilidade do pacote DDL base. A disponibilidade de um binário não comprova que a extensão foi criada, carregada ou exercitada. Preservar o inventário existente da imagem ao alterar o DDL.

O pacote base oferece primitivas reutilizáveis. O pacote Prop4You contém DDL de produto separado e não integra a imagem pura. A maturidade de cada artefato de produto deve ser avaliada em sua própria evidência.

## Consequências

O pacote base registra resultados em `base.extension_install_results`. A política atual mantém `cron.database_name=postgres`, registra a extensão como não criada nas bases de produto quando aplicável e agenda nessas bases a partir de `postgres` com `cron.schedule_in_database(...)`. A [política de cron](../../pg18-multidb-cron-policy.md) detalha o procedimento. Perfis futuros de extensões exigem verificação de variantes, recursos e métricas conforme D15 e não são automaticamente implementados por este ADR.
