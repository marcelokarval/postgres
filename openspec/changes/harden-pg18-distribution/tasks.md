# Wave 1 • Infraestrutura

Pré-requisitos de integração — add-platform-baseline. Ver [protocolo de execução](../../README.md).

## 1. DIST-A Release verificável

- [ ] 1.1 Atualizar pin, hashes, entradas Docker e mapa derivado do Nix, mantendo variantes antigas.
- [ ] 1.2 Executar scripts/validate-pg18.sh completo e smoke-pg18-full-parity.sh em runner isolado, comparar com RC1.
- [ ] 1.3 Comprovar os dois cenários DIST-A e anexar evidência de que slim e full informam versão, hashes, SBOM e resultado da matriz de paridade incluindo UUIDv7 e PGMQ.

## 2. DIST-B Perfil Swarm

- [ ] 2.1 Separar perfil local de release por digest e dimensionar buffers, pool, conexões e logging.
- [ ] 2.2 Medir RAM de pico, planos paralelos, erros e reinícios em carga fixa e testar configuração inválida.
- [ ] 2.3 Comprovar os dois cenários DIST-B e anexar evidência de que healthcheck e carga representativa passam com margem de memória documentada, sem OOM.

## 3. DIST-C CI por impacto

- [ ] 3.1 Mapear caminhos e jobs de imagem, DDL e integração na CI sem exigir Nix em todo PR de documentação.
- [ ] 3.2 Testar matriz de paths e resultado negativo de skip em runner compatível.
- [ ] 3.3 Comprovar os dois cenários DIST-C e anexar evidência de que o workflow inclui testes correspondentes, SHA, versão e logs sanitizados.

## 4. Encerramento

- [ ] 4.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate harden-pg18-distribution --strict --no-interactive`.
