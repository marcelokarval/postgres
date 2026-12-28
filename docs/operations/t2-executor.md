<!-- impact: infra governance -->
# Executor de candidato de evidência PG18

`scripts/run-pg18-t2.py` executa as fases individuais do validador, constrói a imagem com uma tag aleatória local, captura seu ID efetivo e usa esse ID tanto no harness Docker quanto no smoke de paridade. Confere a versão relatada pelo smoke com o pin de `nix/config.nix`, salva um manifesto e uma síntese distinta para cada check e invoca `scripts/pg18-runtime-proof.py` antes de disponibilizar `manifest.json`. Antes das fases, executa `python3 scripts/check-pg18-harness.py` no diretório do snapshot, exigindo sucesso e as duas confirmações ShellCheck; Nix e ShellCheck são necessários. O manifesto é uma declaração candidata, não aprovação de T2, release ou progresso de tarefa.

Execute somente em host descartável dedicado, com daemon Docker local exclusivo e sem outros contêineres. O harness existente publica a porta 5434 e inicia um mock HTTP na porta 8880 no host; mantenha essas portas livres e isole-as de outros usuários e serviços. A checagem de contêineres vazios não comprova exclusividade nem impede concorrência: o operador deve garanti-las durante toda a execução. O processo deixa a imagem e sua tag aleatória no daemon dedicado; descarte o ambiente conforme sua política. Não use daemon remoto, ambiente de produção ou serviços compartilhados.

Com checkout limpo e commitado, Nix, Docker e dependências instalados, execute explicitamente:

```sh
python3 scripts/run-pg18-t2.py --isolated-daemon \
  --docker-socket /caminho/para/docker.sock \
  --output-dir /caminho/novo/pg18-evidencia
```

O socket deve ser Unix local e o diretório de saída deve ser novo e externo ao checkout. O código executado é exportado do HEAD; arquivos não rastreados e ignorados não entram no contexto de build. O processo rejeita falhas, checkout alterado, imagem sem ID válido, versão divergente ou manifesto recusado pelo verificador. Em falha, não há `manifest.json`; o diretório pode conter sínteses parciais e deve ser tratado como incompleto. A saída do preflight, das fases e do smoke é verificada em arquivo temporário privado, com leitura limitada, e descartada. Cada etapa exige as linhas reais de conclusão na ordem esperada; o smoke exige uma única identidade, versão e conclusão nessa ordem. Saída bruta de subprocessos e logs temporários não são publicados; as sínteses registram resultados, não detalhes diagnósticos. O smoke verifica também sua própria identidade e sinal de conclusão. O `TMPDIR` dos subprocessos aponta para o diretório temporário privado da execução, incluindo artefatos preservados pelo harness quando falha; ele é removido na saída normal e em falhas tratadas. Em aborto abrupto (por exemplo, SIGKILL ou queda da máquina), a limpeza não é garantida: inspecione e remova o diretório `pg18-t2-*` remanescente conforme a política do host. Os arquivos de saída devem ser protegidos pelo operador.

A construção existente usa fontes de rede, inclusive comandos `curl` e `git clone` em `Dockerfile-18`, e Nix pode baixar dependências. O executor não publica imagens nem aponta para bancos externos, mas não impõe isolamento de rede aos subprocessos. Para uma política sem acesso externo, use um ambiente previamente provisionado, com bloqueio de rede apropriado e dependências disponíveis; a construção pode falhar se elas não estiverem em cache.

A verificação local do executor usa doubles, sem Docker ou Nix reais:

```sh
python3 scripts/test-pg18-t2.py
```
