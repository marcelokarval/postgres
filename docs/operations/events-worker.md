# Worker de eventos: modelo offline

<!-- impact: events governance -->

O laboratório `workers/events_lab` modela um worker independente em memória. Não conecta PGMQ, inicia serviços ou comprova paridade T2; a implementação real deve garantir atomicidade e durabilidade no banco.

Cada transição dependente do relógio usa uma única leitura finita; prazos calculados não finitos e jitter booleano são rejeitados antes de alterar o estado. Uma reserva elegível confere token de posse e conta uma tentativa. Renovação e conclusão exigem token atual e prazo ainda válido. Ao expirar, o dono encaminha a tentativa para reconciliação; resultado desconhecido permanece em revisão e somente ausência comprovada permite nova tentativa dentro do limite. Falha transitória confirmada usa jitter uniforme fornecido pelo chamador entre zero e o backoff exponencial limitado. Falha permanente ou esgotamento grava diagnóstico na DLQ antes de arquivar; uma falha de gravação preserva a reserva.

O redrive exige autorização vinculada ao job, motivo e identificador de solicitação. Chamadores novos devem fornecer `tenant` explicitamente: divergência é rejeitada mesmo em replay. O parâmetro omitido mantém compatibilidade com o contrato antigo, que pressupõe autorização já restrita ao tenant do próprio job; essa interface não realiza autenticação nem é fronteira de segurança. Um replay autorizado com mesmo ID e motivo devolve a geração existente; conflito é rejeitado. Nova geração conserva a chave de efeito e só parte de falha comprovada, sem reserva ativa.

Execute `python3 -m unittest discover -s workers/events_lab -v` para verificar os doubles. A prova é exclusivamente offline: não demonstra transações, concorrência real, autorização de produção ou integração de transporte.
