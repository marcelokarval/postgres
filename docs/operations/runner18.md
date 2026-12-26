<!-- impact: infra governance -->
# Runner dedicado para validação PG18

O workflow `.github/workflows/pg18-validation-self-hosted.yml` é somente manual (`workflow_dispatch`) e usa o runner `[self-hosted, karval-pg18-x64]`. Ele não instala nem registra o runner. Reserve **um único runner de um único executor** com esse label para esta lane, em Linux x86_64 dedicado, sem outros workflows ou repositórios no host durante a prova. O grupo de concorrência fixo serializa execuções desta lane em todas as refs no mesmo repositório; não bloqueia outros grupos, repositórios ou processos do host. O GitHub pode substituir uma execução pendente por outra mesmo sem cancelar a execução em andamento. O limite do job é 720 minutos; não é garantia de conclusão nesse prazo.

Use ref confiável e revise os comandos antes de despachar: checkout de código arbitrário e Docker dão poder equivalente ao operador do host. O checkout não persiste credenciais. Evite segredos em flake, logs de compilação, URLs, configuração do Nix e variáveis do host. A action de preflight não imprime ambiente nem configuração; o script de validação e ferramentas de build podem produzir saída própria. Revise logs antes de compartilhá-los. Os diagnósticos de journal do Nix que o script gera em falha ficam no host e são excluídos do artifact porque podem conter informações sensíveis. Logs dos builds são salvos em diretório próprio de run/attempt, com `nix/` e `docker/` separados para preservar os dois arquivos `summary.txt`, e enviados ao artifact; podem incluir conteúdo produzido pelos comandos e não são uma sanitização automática. A política de acesso e retenção de artifacts do repositório também se aplica.

## Pré-requisitos e preflight

Instale previamente Nix **2.34.6**, Python 3, git e ferramentas de runner; `/nix` deve existir e o usuário do runner deve conseguir consultar e adicionar um arquivo de teste ao store efetivo. A action testa CLI e avaliação offline de um flake mínimo, acesso de escrita ao store, `system-features` contendo `kvm`, abertura de `/dev/kvm` e ioctl KVM_GET_API_VERSION. A VM NixOS e o daemon Nix podem ter permissões diferentes do usuário do runner: o preflight não garante que o build da VM termine. O host deve ter cgroup v2 legível e controlador de memória e CPU expostos ao processo, inclusive ancestrais visíveis. Uma hierarquia indisponível ou ilegível falha fechada; arquivos de limite ausentes apenas na raiz da hierarquia são tolerados, pois o kernel pode não expô-los ali.

As variáveis de repositório abaixo são inteiros positivos e definem limites mínimos de preflight. Uma configuração vazia usa o padrão; ajuste conforme o espaço, cache e carga do host. São limiares conservadores de partida, não cálculo de capacidade nem reserva de recursos.

| Variável | Padrão | Verificação |
|---|---:|---|
| `PG18_MIN_DISK_GIB` | 100 | bytes disponíveis ao usuário no filesystem de `/nix` |
| `PG18_MIN_MEMORY_GIB` | 16 | mínimo entre MemAvailable e limite menos uso de cada cgroup v2 visível |
| `PG18_MIN_CPUS` | 4 | menor entre afinidade e quota/period de cada cgroup v2 visível |

A configuração do job habilita `nix-command flakes`, limita `max-jobs` a 1 e `cores` a 2; políticas do daemon e sandbox ainda se aplicam. Esses valores limitam concorrência de builds Nix, não todos os subprocessos nem todas as VMs. Exija quota e isolamento também no host. Armazenamento temporário, Docker e workspace podem usar outros filesystems e precisam de capacidade própria; o preflight não os dimensiona. Nested virtualization, pressão de memória e builds frios podem aumentar muito o tempo. Não execute coleta de lixo ou apague caches em uso para contornar preflight.

Com `docker_test=true` (padrão), o preflight também exige CLI Docker e acesso ao daemon; o workflow instala/configura Buildx depois, sem exigir plugin previamente instalado. O teste ainda pode falhar por falta de capacidade, permissões, rede ou recursos do Docker. Com `docker_test=false`, a fase Docker é omitida e o resultado não prova runtime de imagem.

## Execução e escopo

Na aba Actions, escolha **PG18 Validation (Self-Hosted)**, a ref confiável e os dois campos booleanos. A validação PG18 usa `scripts/validate-pg18.sh`: primeiro build e checks, depois, se solicitada, a validação Docker. Falha anterior interrompe os passos seguintes e o artifact é tentado mesmo em falha. A opção `legacy_regression` é independente e **false por padrão**; quando true, após o PG18, executa com logs e `pipefail`:

```sh
nix build --no-link -L .#checks.x86_64-linux.ext-pgmq
nix build --no-link -L .#checks.x86_64-linux.ext-postgis
```

Os checks reais definem cenários de PostgreSQL 15, 17 e OrioleDB 17 em VMs NixOS; não são checks PG18. Cache Nix pode reutilizar resultado já construído: use políticas de evidência e ambiente apropriadas se precisar comprovar nova execução, pois o workflow não força `--rebuild`. Se o primeiro check falhar, o segundo não executa. Os logs distinguem o caminho `legacy/`. Um run verde comprova apenas as fases efetivamente executadas na ref e no host observados; não é publicação, homologação da imagem, prova de produção ou substituto da revisão e evidência exigidas em governança.

Se KVM não estiver disponível, use um host Linux dedicado com virtualização habilitada e permissões adequadas ou uma lane hospedada que realmente ofereça KVM; não substitua a prova de VM por PGlite nem marque a etapa como aprovada. Para falha de capacidade, aumente recursos ou escolha outra máquina; uma redução de limiar exige avaliação do operador. Caso Docker não esteja disponível, rode com `docker_test=false` para a parte Nix e execute a prova de runtime separadamente em host adequado. Consulte [guia de instalação](../pg18-self-hosted-runner.md) e [validação PG18](pg18-proof-ci.md).
