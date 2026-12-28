<!-- impact: events governance -->
# Preparação offline do worker 3.1

`workers/events_lab` contém apenas modelos e doubles em memória. Não inicia worker, fila, banco ou serviço e não prova entrega, atomicidade ou paridade T2. Execute:

```sh
python3 -m unittest discover -s workers/events_lab -v
```

Cada `reserve` cria token de posse próprio e contabiliza uma tentativa. `renew` e `finish` exigem token, mensagem, owner e prazo atual; repetir o mesmo nome de owner não recupera a posse anterior. O deadline é exclusivo: no instante de expiração já não se pode confirmar. Uma tentativa expirada passa a `reconciling` via `recover_expired`; somente ausência confirmada permite nova tentativa, respeitado o limite. Resultado desconhecido e ausência após esgotar o limite ficam para revisão. Sucesso confirmado na reconciliação encerra a intenção no modelo; o arquivamento posterior da mensagem de transporte não está implementado.

Falha transitória confirmada abaixo do limite usa jitter entre zero e o teto calculado; falha definitiva ou esgotamento confirmado registra DLQ antes do archive. Falha da escrita mantém mensagem recuperável; se archive falhar, a repetição conserva um único diagnóstico. O redrive requer autorização, motivo e identidade da solicitação; uma repetição com a mesma identidade e motivo devolve a geração anterior, com autorização novamente verificada. Mudança de motivo com a mesma identidade, resultado incerto, efeito confirmado ou intenção ativa não iniciam outra geração. A geração nova preserva a chave do efeito; a identidade de solicitação pertence ao histórico da intenção.

A reconciliação do provedor no double trata envio como resultado desconhecido até confirmação; repetição desse teste não envia novamente. Isso não garante idempotência de um provedor real: a integração precisa de contrato de chave idempotente, persistência durável e reconciliação autorizada antes de repetir efeitos, inclusive após crash e timeout.

O contador de fencing, estado, solicitação de redrive e verificação de posse são locais e sequenciais. Em produção devem ser persistidos e comparados atomicamente junto às transições e à fila, com escopo de tenant e autorização verificados, para evitar corridas entre processos, reinícios e escritas tardias. O double não oferece isolamento concorrente, emissão de efeitos, scheduler, integração PGMQ, observabilidade ou recuperação do transporte. As provas reais de QUE-A e dos cenários T2 continuam pendentes e esta preparação não altera progresso ou aceite.
