# Prova offline do plano DDL-A

<!-- impact: ddl governance -->

A prova executa a CLI real `scripts/ddl-plan.py` em uma raiz temporária com manifesto e arquivos SQL sintéticos. Execute na raiz do repositório:

```sh
python3 scripts/test-ddl-dryrun-proof.py
```

O comando requer Python 3 e não precisa de PostgreSQL ou `psql`. Uma cópia da CLI é usada porque ela resolve os arquivos relativos à própria raiz. Cada caso recebe diretório temporário próprio e é removido ao terminar. O ambiente coloca um `psql` sentinela no `PATH`, fornece uma URL inválida e bloqueia conexões pelos pontos de entrada de socket Python instrumentados; a saída também é verificada quanto à URL e a tentativas interceptadas. Os arquivos SQL são comparados antes e depois de cada execução.

| Cenário OpenSpec | Verificação |
|---|---|
| DDL-A Aceite / BR-PLAN-OK | Dois pacotes com diretórios finais homônimos e IDs distintos, ligados por dependências, produzem duas saídas idênticas. A prova compara a sequência completa de IDs, versões, caminhos qualificados, hashes SHA-256, modo e capacidades. |
| DDL-A Exceção / BR-PLAN-EX | Ciclo, ID duplicado e dependência ausente retornam erro, sem saída de plano; os erros de dependência identificam a cadeia. |
| DDL-A Exceção | Checksum do manifesto divergente e schema de tracking incompatível também abortam sem saída de plano. |

O resultado é uma prova T0 do planejador offline e dos dados sintéticos, não uma prova de apply, de conexão ou de estado real do ledger. O bloqueio de socket cobre as interfaces Python instrumentadas e a sentinela detecta chamadas a `psql` pelo `PATH`; não é um sandbox de rede de sistema. O checksum divergente representa drift entre arquivo e manifesto, não drift de migration já instalada; a compatibilidade do schema é a declarada no manifesto, não a inspeção de um banco. A validação de ledger, serialização e atomicidade exige suas provas específicas. A CLI legada `apply-ddl-package.sh --dry-run` opera por diretório e não implementa este contrato de IDs qualificados; esta prova usa o planejador versionado, não a CLI legada.
