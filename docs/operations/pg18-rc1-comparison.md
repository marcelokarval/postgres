<!-- impact: infra governance -->
# Comparação offline do smoke RC1 e candidato PG18

Esta preparação apoia `harden-pg18-distribution/1.2` e a evidência de CI de 3.3. Ela não executa Docker, não concede aceite e não demonstra paridade funcional, teste T2, matriz completa, nem validação de `scripts/validate-pg18.sh`. O sucesso indica apenas que os relatórios e metadados fornecidos satisfazem as verificações estruturais. Os arquivos podem ser fabricados ou associados incorretamente; o operador deve preservar a procedência, o ambiente, os comandos e os resultados de build e inspeção. O SHA indicado identifica o HEAD do checkout usado para comparar; por si só não vincula a imagem ao código, nem identifica alterações locais não commitadas.

A referência autoritativa desta comparação é a referência por digest de `docs/releases/18.0.0.001-karval-pure-rc1.md`, também presente no README: `registry.arthuragrelli.com/supabase-postgres@sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f`. Há registro histórico de `sha256:edf25ff4c3f74c315874145b3fb5eff1b3b98560cf9d8c21e815831bf370326e` em `docs/pg18-rc1-registry-publish-evidence.md` e `docs/pg18-rc1-final-report.md`. Não trate os digests como equivalentes: resolva a divergência com evidências de publicação antes de qualquer promoção. Este comparador exige `c477d514…` e não resolve essa história.

## Coleta isolada

Use um daemon Docker dedicado e descartável, sem workloads ou dados compartilhados. O smoke remove o contêiner com o nome indicado; escolha nomes exclusivos e confirme que estão livres. Providencie acesso autorizado ao registry e construa o candidato a partir de um checkout identificado e limpo, preservando evidências do build. O exemplo usa ID local imutável para o candidato e digest de registry para RC1, nunca uma tag flutuante. `docker image inspect` deve retornar um único ID completo `sha256:...`; o digest de registry e o ID local são identidades diferentes. Guarde logs em diretório privado e revise-os antes de compartilhar; o smoke pode imprimir diagnósticos do contêiner.

Execute os dois blocos abaixo na mesma sessão Bash descartável, para preservar as variáveis e as opções de shell.

```bash
set -euo pipefail
umask 077
evidence_dir="$(mktemp -d /tmp/pg18-comparison.XXXXXXXX)"
run_id="$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
rc_ref='registry.arthuragrelli.com/supabase-postgres@sha256:c477d5146ea51f235b811c093363c3ed5d8a342dbed8efac7635a1b9779e2f9f'
# Obtenha previamente candidate_id do build e confirme seu vínculo com candidate_sha.
candidate_id='sha256:SUBSTITUA_PELO_ID_LOCAL_COMPLETO'
candidate_sha="$(git rev-parse HEAD)"
[[ "$candidate_id" =~ ^sha256:[0-9a-f]{64}$ ]]
[[ "$candidate_id" != sha256:0000000000000000000000000000000000000000000000000000000000000000 ]]
docker pull "$rc_ref"
docker image inspect "$rc_ref" --format '{{.Id}}' > "$evidence_dir/rc.inspect"
rc_id="$(cat "$evidence_dir/rc.inspect")"
docker image inspect "$candidate_id" --format '{{.Id}}' > "$evidence_dir/candidate.inspect"
# Pare antes dos smokes se qualquer inspeção for inválida ou divergente.
candidate_inspected="$(cat "$evidence_dir/candidate.inspect")"
[[ "$rc_id" =~ ^sha256:[0-9a-f]{64}$ ]]
[[ "$candidate_inspected" =~ ^sha256:[0-9a-f]{64}$ ]]
[[ "$rc_id" != sha256:0000000000000000000000000000000000000000000000000000000000000000 ]]
[[ "$candidate_inspected" != sha256:0000000000000000000000000000000000000000000000000000000000000000 ]]
test "$candidate_inspected" = "$candidate_id"
test "$rc_id" != "$candidate_id"
test "$rc_id" != "${rc_ref##*@}"
test "$candidate_id" != "${rc_ref##*@}"
```

O bloco atual de wal2json consulta `output_plugin_libraries`, disponível somente a partir de PG 18.6 (veja `docs/operations/wal2json.md` e `nix/checks.nix`). A RC1 18.0 não pode executar esse bloco. Gere uma cópia temporária a partir do smoke do checkout: a preparação confere as âncoras e o hash exato do bloco e remove somente esse bloco, sem executar Docker. Ela recusa alterações ao bloco e destino existente. Preserve o JSON de hashes e o script preparado junto aos demais arquivos de evidência; confira a procedência do checkout. O candidato usa o smoke oficial completo, com wal2json. A coleta RC1 não testa decodificação wal2json, portanto não existe comparação dessa capacidade.

Execute cada smoke no mesmo checkout e registre o status imediatamente. O exemplo funciona também quando o smoke falha; não use pipeline com `tee`, que pode capturar o status errado. Os nomes incluem um UUID novo para cada coleta.

```bash
python3 tests/pg_upgrade/scripts/compare_pg18_rc1.py --prepare-rc1 "$evidence_dir/rc-smoke.sh" > "$evidence_dir/preparation.json"
if "$evidence_dir/rc-smoke.sh" --image "$rc_ref" --expected-image-id "$rc_id" --name "pg18-rc1-$run_id" > "$evidence_dir/rc.log" 2>&1; then rc_status=0; else rc_status=$?; fi
printf '%s\n' "$rc_status" > "$evidence_dir/rc.status"
if scripts/smoke-pg18-full-parity.sh --image "$candidate_id" --expected-image-id "$candidate_id" --name "pg18-candidate-$run_id" > "$evidence_dir/candidate.log" 2>&1; then candidate_status=0; else candidate_status=$?; fi
printf '%s\n' "$candidate_status" > "$evidence_dir/candidate.status"
python3 tests/pg_upgrade/scripts/compare_pg18_rc1.py \
  --rc-log "$evidence_dir/rc.log" --rc-status "$evidence_dir/rc.status" \
  --rc-inspect "$evidence_dir/rc.inspect" --rc-id "$rc_id" \
  --candidate-log "$evidence_dir/candidate.log" --candidate-status "$evidence_dir/candidate.status" \
  --candidate-inspect "$evidence_dir/candidate.inspect" --candidate-id "$candidate_id" \
  --candidate-sha "$candidate_sha" > "$evidence_dir/comparison.json"
```

O comparador exige a referência RC1 exata, IDs distintos e iguais aos registrados no smoke e no inspect capturado, status zero, marcos únicos na ordem de cada perfil (sem marco de decodificação na RC1 e obrigatório no candidato), todas as linhas `OK` das extensões, versão RC1 18.0, versão candidata do pin `nix/config.nix`, preload e marcador final. Produz hashes SHA-256 dos arquivos de entrada, hash do pin, hash de fonte Nix e SHA do candidato; não imprime o conteúdo dos logs. Uma falha devolve status não zero e diagnóstico sem linhas do log. O status e o inspect são arquivos fornecidos pelo operador, não atestados independentes. A verificação é intencionalmente estrita e pode precisar de atualização se o formato do smoke ou do pin mudar.

Teste sintético offline:

```bash
python3 -m unittest discover -s tests/pg_upgrade/tests -p 'test_compare_pg18_rc1.py' -v
```

Revise e sanitize a evidência antes de anexá-la. Completar 1.2 ainda requer validação real isolada, análise funcional e revisão; 3.3 requer os cenários DIST-C e evidências de workflow, SHA, versão e logs sanitizados. Nenhum desses gates é concluído por esta ferramenta.
