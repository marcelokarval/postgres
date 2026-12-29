<!-- impact: infra governance -->
# Runner Linux dedicado para PG18

O caminho operacional, limites, isolamento, sinais de falha e escopo estão em [runner18](operations/runner18.md). A configuração abaixo descreve uma instalação possível; nenhum host ou runner é criado ou registrado por este documento. Escolha um servidor ou VM Linux x86_64 dedicado com KVM funcional, cgroup v2, `/nix` persistente com capacidade suficiente, Nix 2.34.6, Python 3, git e acesso à rede exigido pelos builds e pelo GitHub. Docker e acesso ao daemon são necessários apenas para a fase Docker. Adicione `kvm` aos `system-features` da configuração efetiva do Nix e garanta que o usuário do runner e o daemon consigam acessar os recursos necessários. Use a documentação oficial do Nix e do GitHub correspondente ao seu ambiente para instalação e operação.

No GitHub, abra as configurações de Actions do repositório e siga as instruções atuais para adicionar um runner Linux x64. Use um token de registro temporário de forma privada, instale o runner como usuário de serviço dedicado, aplique o label `karval-pg18-x64` e configure um único processo/executor para este host. Não imprima, versione nem inclua token ou credenciais em logs. Restrinja o acesso ao host e ao grupo do runner a código e operadores confiáveis; o socket Docker oferece controle elevado sobre a máquina. Verifique que nenhum outro runner, repositório ou serviço disputa o host. A simples presença do label não verifica essas condições.

Instale e configure o serviço conforme o ambiente. Em seguida, confira a disponibilidade do runner no GitHub e acione manualmente a lane descrita no guia operacional. O preflight falha antes dos builds se os requisitos observáveis não forem atendidos. Confira o resultado e os logs de cada fase no run correspondente; registrar um runner não prova que a validação passou.

O antigo exemplo `docker/pg18-self-hosted-runner/` permanece um artefato separado: exige privilégios, volumes e socket Docker e, por si só, não demonstra acesso real a KVM, cgroup v2 ou Nix daemon utilizável dentro do container. Não o considere equivalente ao host dedicado sem verificar todos os requisitos e a própria execução. Evite `latest` e registre versões e origem de qualquer imagem usada. Para host sem KVM ou Docker, use as rotas de fallback no guia; a ausência de uma fase deve ser registrada como não executada.

## Host nativo dedicado para T2

Use uma VM Linux x86_64 dedicada, com virtualização KVM habilitada e apenas um executor GitHub Actions, restrito a este repositório e a código confiável. Não use o contêiner Compose acima como host T2: os testes precisam de KVM, Nix e daemon Docker locais. O operador garante exclusividade durante todo o job, inclusive contra processos locais e outros repositórios; o preflight observa um instante e não é um bloqueio. A configuração do GitHub deve impedir outros jobs e usuários de acessar o runner ou o daemon. Docker concede privilégios equivalentes aos do host. Mantenha apenas um runner online com o label da lane por vez, inclusive durante a troca entre modos; pare e desregistre o anterior antes de disponibilizar o seguinte. Separe o ciclo de vida do worker do volume de cache. Para prova T2, use uma VM descartável ou restaure um snapshot limpo antes de cada job; não reutilize workspace, diretório do runner, credenciais ou estado Docker de jobs anteriores. Preserve o volume `/nix` entre workers, sem segredos ou dados privados nos builds, e monte-o em somente um worker por vez. Para validações comuns, um serviço persistente dedicado é possível, sem reivindicar o isolamento T2.

1. Provisione um volume filesystem dedicado para `/nix`, com capacidade e backups conforme a política local. Configure a montagem por UUID em `/etc/fstab` e monte antes de instalar Nix; não formate nem monte sobre um `/nix` existente sem migrar dados e confirmar o dispositivo. Um exemplo de entrada, após criar o filesystem e identificar o UUID correto com `blkid`, é `UUID=<UUID_DO_FILESYSTEM> /nix ext4 defaults 0 2`. Confirme `findmnt --target /nix` e a montagem após reboot; falhas de montagem devem impedir o serviço do runner de iniciar. Configure dependência systemd `RequiresMountsFor=/nix` no serviço do runner, verifique a unidade resultante com `systemctl cat` e reinicie o serviço apenas após validação.
2. Instale Nix **2.34.6** e configure `nix-command flakes` e `system-features = kvm` efetivos para o usuário e daemon; instale Python **3.12 ou superior**, PyYAML **6.0.3**, Git, Bash, ShellCheck, gzip, sha256sum, Docker CLI/daemon local e plugin Buildx global. Veja o exemplo de preparação abaixo. Não configure `NIX_REMOTE` ou `NIX_STORE_DIR` para o serviço. Autorize o usuário do runner a acessar KVM, store e socket Docker local. O preflight existente também avalia capacidade e cgroup v2, flakes, store e ioctl KVM; consulte [runner18](operations/runner18.md) para limites.
3. Gere um UUID público e aleatório para identificar este cache (`python3 -c 'import uuid; print(uuid.uuid4())'`). Registre-o fora do volume, como variável de repositório `PG18_NIX_CACHE_ID`; não é segredo. Depois de montar o volume, o administrador deve criar somente `/nix/pg18-runner-state` e atribuí-lo ao usuário do runner (por exemplo, `sudo install -d -m 0700 -o RUNNER -g RUNNER /nix/pg18-runner-state`, substituindo usuário e grupo reais), sem alterar a propriedade de `/nix` inteiro. No mesmo usuário e ambiente do runner, depois de instalar Nix, execute uma única vez `python3 docker/pg18-self-hosted-runner/native/host.py init-cache --cache-id UUID_DO_CACHE`. O comando cria uma prova no store e pede ao Nix uma raiz indireta de GC; repetição com a mesma identidade é idempotente. Não remova a raiz nem execute GC durante jobs. A raiz protege apenas a prova de identidade; ela não fixa os produtos dos builds. Persistir o store permite reaproveitá-los enquanto ainda existirem, mas GC pode removê-los; retenção de produtos exige política e raízes próprias. A verificação `python3 docker/pg18-self-hosted-runner/native/host.py check --cache-id UUID_DO_CACHE` exige o volume separado montado, a identidade e prova registradas no store local, Nix exato, ferramentas e Docker local sem contêineres, com driver Buildx `docker`. O check valida o link e consulta a prova ao Nix, mas não inspeciona independentemente o registro da raiz de GC nem atesta por si só que a configuração efetiva do daemon aponta para store local: o operador deve verificar configuração, daemon e raiz de GC ao provisionar e restaurar. Não use store remoto nem substitutos de daemon remotos. O preflight existente deve ser executado também: `host.py check` não o substitui.
4. Registre o runner nativo como serviço com os procedimentos oficiais do GitHub (`config.sh` e `svc.sh`), usando token temporário obtido na interface e sem gravá-lo em scripts, logs, imagem ou volume. Aplique o label exigido pelo workflow, isole o runner e confirme o serviço e a montagem após reiniciar. Forneça `PG18_NIX_CACHE_ID` pela variável do repositório ao job. Para validação comum, o serviço dedicado pode permanecer registrado. Para T2, use o ciclo de uma única execução descrito abaixo; não persista diretório de trabalho ou configuração do runner de prova.
5. Antes do job e com o daemon dedicado vazio de contêineres, pré-carregue a RC1 pelo digest autoritativo da [comparação RC1](operations/pg18-rc1-comparison.md): `docker pull registry.arthuragrelli.com/supabase-postgres@sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f`. Use acesso autorizado ao registry sem colocar credenciais em scripts. Imagens pré-carregadas são permitidas; contêineres, inclusive parados, não são. O guia da comparação explica a divergência histórica de digest e a inspeção de identidade.

Na lane manual T2 nativa, selecione a branch `develop` confiável, `t2_isolated=true`, `docker_test=true` e `legacy_regression=false`; configure também a variável do repositório `PG18_T2_ISOLATED` com valor `true`. Essa declaração é uma confirmação operacional e não cria isolamento. O resultado só cobre as fases efetivamente executadas. Em caso de falha da identidade ou montagem, pare o runner, verifique UUID, filesystem, raiz de GC e procedência do volume; não rode `init-cache` para mascarar uma divergência. Restaure o volume e a identidade esperados a partir de backup ou provisione um volume novo e registre conscientemente um novo UUID antes de inicializá-lo. A prova identifica o cache, mas não atesta integridade contra operador malicioso nem garante exclusividade ou sucesso do build.


### Dependências e serviço

Em uma imagem de VM preparada por administrador, use, por exemplo, um ambiente virtual fora do workspace para que o mesmo `python3` usado pelo serviço tenha o pacote fixado. Ajuste a origem dos pacotes e o PATH à distribuição, e mantenha a imagem atualizada:

```bash
sudo python3.12 -m venv /opt/pg18-runner-python
sudo /opt/pg18-runner-python/bin/python -m pip install 'PyYAML==6.0.3'
/opt/pg18-runner-python/bin/python -c 'import sys, yaml; print(sys.version, yaml.__version__)'
```

Instale o pacote oficial `docker-buildx-plugin` da distribuição ou do repositório Docker para **todos os usuários**, ou instale o binário verificado em um diretório de plugins global da instalação Docker, como `/usr/local/lib/docker/cli-plugins/docker-buildx`. Não dependa apenas de `~/.docker/cli-plugins`: o executor T2 pode usar `DOCKER_CONFIG` temporário. Como usuário do runner, confirme CLI, daemon e plugin com configuração vazia (o diretório criado é temporário):

```bash
config_tmp="$(mktemp -d)"
DOCKER_CONFIG="$config_tmp" docker --host unix:///var/run/docker.sock buildx version
DOCKER_CONFIG="$config_tmp" docker --host unix:///var/run/docker.sock buildx inspect
rmdir "$config_tmp"
```

A saída deve ter exatamente uma linha `Driver: docker`; o isolamento de `DOCKER_CONFIG` não compartilha credenciais do registry. Providencie o acesso para o pré-carregamento RC1 antes da execução e sem gravar segredos no cache.

O `runsvc.sh` do runner carrega o PATH salvo em `.path` e pode sobrescrever o PATH definido no systemd. Antes de executar `./config.sh` como o usuário do serviço, exporte o PATH que deverá ser usado pelo runner:

```bash
export PATH="/opt/pg18-runner-python/bin:/nix/var/nix/profiles/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
# Execute ./config.sh interativamente como usuário do runner, sem salvar token em script.
```

Em um runner já configurado, pare primeiro o serviço; como usuário do serviço e no diretório de instalação do runner, exporte o mesmo PATH e execute `./env.sh` para atualizar `.path`, depois reinicie o serviço. Confira em um job controlado, no contexto efetivo do runner, `command -v python3`, `python3 --version`, `python3 -c 'import yaml; print(yaml.__version__)'`, `command -v nix` e `nix --version`: devem apontar para o Python 3.12+, PyYAML 6.0.3 e Nix 2.34.6 preparados. Verificar somente o shell do administrador ou o ambiente do systemd não comprova o PATH do job.

Após instalar o serviço com `svc.sh`, identifique seu nome em `systemctl list-units 'actions.runner*'` e, como administrador, execute `sudo systemctl edit NOME_DO_SERVICO`. Um drop-in de exemplo é:

```ini
[Unit]
RequiresMountsFor=/nix
ConditionPathIsMountPoint=/nix

[Service]
Environment="PATH=/opt/pg18-runner-python/bin:/nix/var/nix/profiles/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
Environment="NIX_CONFIG=experimental-features = nix-command flakes"
```

Esse `NIX_CONFIG` habilita apenas os comandos experimentais; configure `system-features = kvm` na configuração efetiva do Nix/daemon, preservando outras features necessárias. Confira o PATH real e o Nix instalado no host. O workflow pode fornecer seu próprio `NIX_CONFIG`; confirme também a configuração efetiva dentro do job. Execute `sudo systemctl daemon-reload`, confira `systemctl cat NOME_DO_SERVICO` e reinicie o serviço. Após reboot, confira `findmnt --mountpoint /nix`, `systemctl is-active NOME_DO_SERVICO`, o estado do runner no GitHub e execute o preflight completo no contexto do job. Uma montagem errada, serviço inativo ou identidade divergente bloqueia a execução. O drop-in evita iniciar sem montagem, mas não valida sozinho a identidade do volume.

Para validações comuns, mantenha o serviço nativo dedicado ativo e controle acesso, concorrência e limpeza de acordo com o guia operacional. Seu estado persistente pode ter sido alterado por jobs anteriores, portanto isso não comprova T2 isolado.

Para T2, registre um runner GitHub **ephemeral** (`config.sh --ephemeral`, usando registro temporário obtido de forma privada) em uma VM nova ou restaurada de snapshot limpo. O provisionador deve anexar o volume `/nix` com exclusão mútua, preservar os UID/GID numéricos do runner e dos usuários de build do Nix, restaurar e verificar o daemon Nix após a montagem, verificar identidade, preparar o daemon Docker e pré-carregar RC1, e só então disponibilizar esse único runner para um job. A imagem também deve fornecer glibc com `renameat2` funcional, necessária ao executor. No serviço exclusivo T2 adicione `Environment="PG18_T2_HOST=true"` no bloco `[Service]` do drop-in e recarregue o systemd; mantenha essa variável ausente no serviço convencional. Nunca mantenha os dois serviços ou runners com o mesmo label online simultaneamente. O GitHub o desregistra após atribuir um job; configure o serviço para não reiniciar automaticamente esse processo de uma execução (`Restart=no` no drop-in) e impeça que outro serviço ou provisionador registre outro runner no mesmo host ou volume enquanto o job estiver ativo. Após o término e coleta dos resultados, pare o serviço, desmonte o volume e descarte a VM ou restaure o snapshot limpo antes de registrar o próximo runner. A automação do provisionador pode fazer isso sem intervenção manual em cada job, mantendo o token fora de imagens, scripts e logs. Garanta que falhas e cancelamentos também completem a limpeza antes de liberar o volume; a concorrência do workflow, sozinha, não protege contra processos externos ou outros repositórios.
