# Design: Wave 0.4

## Context

A fonte de elegibilidade e aceite continua sendo o [progresso](../../coverage/progress.md). Filas são coordenação transitória, não autoridade sobre dependências ou evidências. O ambiente pode não possuir histórico Git, modelos, runtime T2 ou revisores necessários; nestes casos registrar bloqueio e continuar somente frentes independentes.

## Goals / Non-Goals

Reduzir colisões e latência de feedback sem substituir revisão independente nem alterar as 254 tarefas. Não criar aceite automático, executar trabalho em produção ou reescrever provas históricas.

## Decisions

1. Uma worktree por pacote, base e caminhos reservados explicitamente; serializar arquivos compartilhados e mudanças de manifesto. Validar elegibilidade antes de reservar e novamente antes de preparar. Estado de fila compartilhado entre worktrees é operacional, separado do progresso versionado. Até quatro tarefas em `reserved`/`prepared` ocupam uma vaga por frente; espera por revisão ou runtime libera a vaga, mantendo conflitos de tarefa e caminhos. Retomar execução exige vaga disponível.
2. Preparar candidato com SHA da implementação, fingerprint, escopo e resultados. Hash detecta divergência, não prova execução ou identidade. O autor não aprova o próprio trabalho; revisões técnica e semântica independentes examinam diff, spec e evidência da mesma revisão, sem raciocínio do autor.
3. Revisar continuamente cada incremento em vez de esperar um lote inteiro; uma alteração após o parecer exige avaliar impacto e repetir testes e pareceres afetados. Runtime indisponível fica bloqueado; T0 ou cache não substitui T2.
4. Previsão é estimativa com dados observados, gargalos, amostra e incerteza; nunca altera dependências nem certifica prazo.

## Risks / Trade-offs

Reservas abandonadas precisam de liberação coordenada; compartilhamento incorreto do arquivo de estado pode permitir colisão. Um SHA indisponível, dependência reaberta, revisão ausente ou escopo divergente bloqueia avanço. A fila não assegura controle distribuído entre clones independentes. Conflitos de branches exigem integração e testes sobre o resultado, preservando histórico.

## Migration Plan

Introduzir utilitários e guia sem modificar registros antigos; provar cenários positivos e negativos em fixtures e worktrees descartáveis. Integrar os pacotes, executar checks, registrar resultados e revisão antes de aceitar. Se necessário, desativar a fila e voltar à reserva manual coordenada; não apagar reservas ativas nem alterar evidências como rollback.
