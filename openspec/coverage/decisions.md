# Decisões ratificadas • Wave 0.1

Marcelo Karval aprovou D01–D18 na conversa de revisão do PR #2. Esta transcrição registra a política ratificada; detalhes de implementação e parâmetros operacionais permanecem sujeitos às provas descritas nas specs.

## D01 Dependências

Wave 2A entrega contratos, mock e SDKs; Wave 3 integra o transporte; Wave 2B homologa API real e encerra o change. PGlite rápido pode iniciar após governança.

## D02 Autoridade

OpenSpec governa comportamento; OpenAPI governa HTTP; PostgreSQL governa invariantes e estado; FastAPI identidade, transporte e unidade de trabalho; workers executam efeitos; workflows orquestram; SDK e mock consomem contratos.

## D03 Tenancy

Classificar entidades em global, organizacional, workspace e compartilhado controlado; declarar matriz de acesso e principal; negar por padrão escopo não concedido.

## D04 Lifecycle

Desativação e exclusão são distintas; restaurar inativo por padrão, sem apagar histórico; ativação é comando separado; restrição de dependentes ativos por padrão.

## D05 Unicidade

IDs públicos e mapeamentos não são reutilizados; chave natural permanente ou reutilizável é declarada por entidade, com escopo e conflito de restauração.

## D06 Idempotência

request_id correlaciona requisição, idempotency_key identifica comando dentro do escopo, operation_id acompanha intenção, event_id identifica fato, attempt_id identifica tentativa; repetir resultado confirmado e reconciliar commit incerto.

## D07 Eventos

Identidade UUIDv7 independente de ordem de confirmação; progresso por destino, replay reconciliado, ACK idempotente, retenção e snapshot com checkpoint.

## D08 PGMQ

Domínio controla estado, prioridade e elegibilidade; um protocolo de despacho publica para PGMQ; transporte controla reserva; posse versionada e confirmação coerente.

## D09 Efeitos

Sucesso confirmado, falha transitória, falha definitiva e resultado desconhecido são distintos; reconciliar efeito incerto, incluindo callbacks, cancelamento e recuperação.

## D10 DDL

Lock coordenador; arquivo transacional com ledger no mesmo commit; operação não transacional com intenção, pós-condição e retomada; histórico aplicado imutável.

## D11 JSONB

Schema e limites explícitos por categoria. Metadata base pode usar 64KiB/dez níveis; corpus e evidências têm contrato próprio; schema publicado é imutável.

## D12 Projeções

Publicar autorização explícita, watermark e defasagem; refresh não deve expor escopos indevidos nem declarar resultado antigo atual.

## D13 API

Contratos componíveis e reutilizáveis, erros estáveis, mock e clientes Python/TS/Dart do snapshot, SSE de referência com suplemento de protocolo.

## D14 PGlite

Laboratório rápido antecipado, isolado por tarefa; paridade por prova; concorrência, workers, restore, I/O e desempenho requerem PG18 real.

## D15 Perfis

Catálogo por variante e perfil de extensões, recursos e métricas; parâmetros escolhidos com carga e compatibilidade verificáveis.

## D16 Retenção e recuperação

Prazos por finalidade e bloqueios, RPO/RTO aprovados, restore isolado, reconciliação de efeitos externos antes de reativar.

## D17 Governança

Separar rastreabilidade, revisão semântica, implementação e evidência funcional; revisão independente e controle de alterações do escopo.

## D18 Prop4You

Detalhar capacidades já existentes, incluindo sete gates, feedback e extração; módulos futuros permanecem fora da fase.
