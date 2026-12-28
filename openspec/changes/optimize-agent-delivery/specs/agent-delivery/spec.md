# Entrega coordenada por agentes

## Purpose

Permitir execução paralela verificável sem enfraquecer o plano OpenSpec, sua evidência ou seus gates.

## ADDED Requirements

### Requirement: Reserva e isolamento

A coordenação SHALL reservar tarefa elegível e caminhos antes de distribuir trabalho em worktrees isoladas, detectando conflitos em estado compartilhado da fila.

#### Scenario: Reserva elegível

- **WHEN** tarefa e caminhos estão livres e as dependências foram concluídas
- **THEN** registrar proprietário, worktree e caminhos e permitir preparação após nova verificação

#### Scenario: Reserva recusada

- **WHEN** há colisão, dependência aberta ou histórico necessário indisponível
- **THEN** recusar a operação sem declarar progresso ou substituir a evidência

### Requirement: Evidência e revisão independente

A coordenação SHALL vincular resultados e escopo ao commit testado e solicitar revisões técnica e semântica independentes antes de aceitar.

#### Scenario: Candidato revisável

- **WHEN** implementação e resultados válidos estão identificados
- **THEN** preparar candidato com fingerprint, SHA, escopo e resultados para dois pareceres independentes sem registrar aprovação automática

#### Scenario: Prova ou parecer inválido

- **WHEN** falta runtime ou parecer, muda conteúdo relevante ou a revisão não corresponde ao commit testado
- **THEN** manter pendência, reexecutar provas afetadas e solicitar novos pareceres necessários

### Requirement: Planejamento e consolidação

A coordenação SHALL sequenciar pacotes pelas dependências, preservar provas anteriores e apresentar estimativas como projeções condicionadas a dados observados.

#### Scenario: Integração de pacotes

- **WHEN** pacotes independentes estão prontos
- **THEN** integrar em ordem compatível, verificar o diff resultante e revalidar os cenários impactados

#### Scenario: Divergência ou dados insuficientes

- **WHEN** branches divergem ou faltam dados para previsão
- **THEN** registrar o conflito ou a incerteza, sem declarar conclusão ou prazo garantido
