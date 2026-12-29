# Cursor de eventos: modelo offline

<!-- impact: events governance -->

`deliver-durable-events/2.1` prepara um contrato sintético, sem ativar varredura, worker ou serviços. Execute `python3 -m unittest discover -s workers/events_lab -p 'test_*.py'`. O protocolo v2 vincula versão, destino, checkpoint opaco e expiração ao registro emitido pelo modelo; ele não usa UUID ou sequência como posição. O catch-up examina todas as pendências do destino e reavalia autorização por evento. Uma publicação tardia com ID menor continua visível mesmo após ACK de outro evento. ACK autorizado é individual e idempotente, preservando o primeiro instante; não remove pendências de outros destinos.

Cursor numérico, versão diferente, destino diferente, checkpoint desconhecido, alteração do prazo ou expiração exigem ressincronização. A emissão do cursor v2 depende de autorização e de um callback sintético que confirma snapshot e checkpoint; falha ou exceção não emite cursor. O modelo não cria snapshot consistente real, não prova retenção nem atomicidade, nem implementa transporte ou persistência. O cliente real precisará de snapshot e checkpoint consistentes, replay com deduplicação, controle de concorrência, revalidação de autorização em tempo real e limites de buffer. A interface v1 existente é fixture legada, com checkpoints inseridos diretamente; não é um protocolo confiável para produção nem adaptador de cursor numérico.

Estes testes são T0 offline e não demonstram T2 em PG18, segurança de token, reconexão ou implementação durável.
