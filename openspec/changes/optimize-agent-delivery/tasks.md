# Wave 0.4 • entrega por agentes

Change operacional adicional, fora das 254 tarefas funcionais. As caixas permanecem abertas até evidência e revisão independentes. O [log T0](../../evidence/wave-0-4/checks.txt) registra comandos, versões e resultados no SHA `823e4b5befe8c61c1f8798bb0f483cbb651d5528`; testes usam fixtures e não comprovam execução T2 nem integração final. Os pareceres técnico de `tech14` e semântico de `sem14` aprovaram a Wave 0.4 nesse SHA, incluindo fila, evidências, manifesto, testes T0, guia, Mermaid, OpenSpec e integração CI. A revisão e os resultados estão limitados à revisão indicada; esta atualização de tarefas e a integração final ainda exigem verificação.

Em checkout sintético, `python3 scripts/agent-queue.py list --json` terminou com código 1, sem stdout e com `agent-queue: unknown commit` em stderr; este resultado demonstra bloqueio por histórico ausente, sem comprovar operação em clone completo. A indisponibilidade do modelo designado é exercitada por `test_BR_AGENTROLE_OK_EX` na suíte de governança.

## 1. Fila e isolamento

- [x] 1.1 Implementar reservas de tarefa e caminhos entre worktrees, com elegibilidade e transições verificadas.
- [x] 1.2 Provar caminho feliz e rejeição de colisão, dependência aberta, dono divergente e histórico indisponível.
- [x] 1.3 Exercitar espera por runtime e retomada sem converter bloqueio em aceite.

## 2. Evidência e revisão

- [x] 2.1 Preparar candidato vinculado a commit, fingerprint, escopo e resultados sem alterar o progresso.
- [x] 2.2 Testar invalidação por mudança de escopo, resultado, commit ou dependência e reavaliação de pareceres.
- [x] 2.3 Verificar duas revisões independentes sobre a revisão final, inclusive indisponibilidade de modelo ou revisor.

## 3. Operação e aceite

- [x] 3.1 Documentar CLI, pacotes, exceções, consolidação e estimativas com fontes e limites.
- [x] 3.2 Executar cenários T0, validação OpenSpec estrita e revisão técnica e semântica independentes; registrar comandos, ambiente, SHA e artefatos.
- [ ] 3.3 Integrar e revalidar provas afetadas no commit final; manter bloqueios explícitos e arquivar apenas após aceite integral.
