# Wave 0.4 • entrega por agentes

Change operacional adicional, fora das 254 tarefas funcionais. As caixas permanecem abertas até evidência e revisão independentes.

## 1. Fila e isolamento

- [ ] 1.1 Implementar reservas de tarefa e caminhos entre worktrees, com elegibilidade e transições verificadas.
- [ ] 1.2 Provar caminho feliz e rejeição de colisão, dependência aberta, dono divergente e histórico indisponível.
- [ ] 1.3 Exercitar espera por runtime e retomada sem converter bloqueio em aceite.

## 2. Evidência e revisão

- [ ] 2.1 Preparar candidato vinculado a commit, fingerprint, escopo e resultados sem alterar o progresso.
- [ ] 2.2 Testar invalidação por mudança de escopo, resultado, commit ou dependência e reavaliação de pareceres.
- [ ] 2.3 Verificar duas revisões independentes sobre a revisão final, inclusive indisponibilidade de modelo ou revisor.

## 3. Operação e aceite

- [ ] 3.1 Documentar CLI, pacotes, exceções, consolidação e estimativas com fontes e limites.
- [ ] 3.2 Executar cenários T0, validação OpenSpec estrita e revisão técnica e semântica independentes; registrar comandos, ambiente, SHA e artefatos.
- [ ] 3.3 Integrar e revalidar provas afetadas no commit final; manter bloqueios explícitos e arquivar apenas após aceite integral.
