# Evidência parcial T2 — harden-pg18-distribution/1.2

- Responsável: proof24; revisões técnica e semântica do registro: no PR de evidências; aceite final T2: pendente. [Execução 51905165967, tentativa 2](https://github.com/marcelokarval/postgres/actions/runs/51905165967/attempts/2).
- PR 22: head `3a864d15384e062595082b06d47be5cdd268ed94`; checkout testado `c6ba81d75b66b540afd0d34a0098498d2977454c`; base `ab8cf3f199b9597a90705e8d1fac7500294d10f4`. O checkout testado não é apresentado como o head da PR.
- Ambiente: GitHub Actions Linux x86_64, Nix, Docker, PostgreSQL 18.7; perfil de validação dividido por jobs. Tag local `pg-docker-test:18`; ID local `sha256:617ec0532a5f03977d6372be19da83676d4d945aa0d252122b34bf1b92880745` é ID de imagem local, não digest de registry nem prova de publicação.
- Dependências: resultados dos oito jobs e artefatos abaixo. Nenhuma aceitação adicional é inferida.
- Alteração: registro documental da execução; compatibilidade de release e reversão operacional não foram avaliadas. Para reverter este registro, reverter seus arquivos de evidência e a entrada de progresso.
- Fixtures de teste do repositório; ambiente descartável do runner. O log de runtime registra limpeza do contêiner. Para reprodução, consultar comandos na matriz; dependências e isolamento do runner são necessários.

| Regra e tarefa | Cenário | Nível | Comando | Esperado | Observado | PASS / FAIL / BLOCKED | Artefato sanitizado |
|---|---|---|---|---|---|---|---|
| harden-pg18-distribution/1.2 | Etapas de validação e runtime Docker | T2 | `scripts/validate-pg18.sh` em fases | Etapas e testes selecionados concluídos | 16 etapas DONE; 50 testes pg_regress PASS | PASS parcial | [resultados.md](resultados.md) |
| harden-pg18-distribution/1.2 | Paridade completa e comparação RC1 | T2 | `scripts/smoke-pg18-full-parity.sh` e comparação RC1 | Smoke executado e resultados comparados com RC1 | Não há evidência de execução nem comparação nestes artefatos | BLOCKED | [resultados.md](resultados.md) |

## Proveniência

A primeira tentativa falhou no download de PostGIS por erro TLS/HTTP 502; a tentativa 2 teve sucesso nos jobs abaixo. O histórico da primeira tentativa não é incluído nos oito ZIPs aqui relacionados; a informação é contextual e não substitui seu log original.

| Job | ID | Resultado |
|---|---:|---|
| PG18 source audit | [160480569723](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160480569723) | success |
| PG18 build (slim) | [160480987819](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160480987819) | success |
| PG18 build (full) | [160480987856](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160480987856) | success |
| PG18 checks (checks-pgmq) | [160482570590](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160482570590) | success |
| PG18 checks (checks-postgis) | [160482570597](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160482570597) | success |
| PG18 checks (checks-extensions) | [160482570642](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160482570642) | success |
| PG18 checks (checks-packages) | [160482570650](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160482570650) | success |
| PG18 docker runtime | [160533136287](https://github.com/marcelokarval/postgres/actions/runs/51905165967/job/160533136287) | success |

| Artefato da tentativa 2 | ID |
|---|---:|
| pg18-docker-runtime-logs | [17902986207](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17902986207) |
| pg18-checks-packages-logs | [17900999544](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17900999544) |
| pg18-checks-extensions-logs | [17899341965](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17899341965) |
| pg18-checks-pgmq-logs | [17895868498](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17895868498) |
| pg18-slim-logs | [17895822912](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17895822912) |
| pg18-sources-logs | [17895762043](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17895762043) |
| pg18-full-logs | [17895703375](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17895703375) |
| pg18-checks-postgis-logs | [17895582635](https://github.com/marcelokarval/postgres/actions/runs/51905165967/artifacts/17895582635) |

Os hashes de cada arquivo original dos oito ZIPs e a matriz de 50 testes estão em [resultados.md](resultados.md). Os artefatos originais permanecem no Actions sujeitos à retenção do GitHub. Nenhum log bruto ou dado de cliente foi copiado para esta evidência.

## Decisão

**BLOCKED.** Falta executar `scripts/smoke-pg18-full-parity.sh` em runner isolado e comparar os resultados com RC1; aceite final T2 também está pendente; o registro parcial passa por revisões técnica e semântica no PR de evidências. Os sucessos individuais não comprovam paridade integral nem autorizam marcar a tarefa como DONE. Responsável pelo registro: proof24.
