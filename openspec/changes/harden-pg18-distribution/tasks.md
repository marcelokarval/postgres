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

- [x] 3.1 Mapear caminhos e jobs de imagem, DDL e integração na CI sem exigir Nix em todo PR de documentação.
- [ ] 3.2 Testar matriz de paths e resultado negativo de skip em runner compatível.
- [ ] 3.3 Comprovar os dois cenários DIST-C e anexar evidência de que o workflow inclui testes correspondentes, SHA, versão e logs sanitizados.

## 4. Wave 0.1 • provas por regra

- [ ] 4.1 [BR-MINOR] Atualizar somente a série 18. Implementar ou verificar a regra e registrar testes BR-MINOR-OK e BR-MINOR-EX em T2. Fase 1; decisões D15.
- [ ] 4.2 [BR-PIN] Fixar fontes e hashes. Implementar ou verificar a regra e registrar testes BR-PIN-OK e BR-PIN-EX em T2. Fase 1; decisões D15.
- [ ] 4.3 [BR-LIB] Resolver bibliotecas pela derivação. Implementar ou verificar a regra e registrar testes BR-LIB-OK e BR-LIB-EX em T2. Fase 1; decisões D15.
- [ ] 4.4 [BR-EXT] Classificar cada extensão por perfil. Implementar ou verificar a regra e registrar testes BR-EXT-OK e BR-EXT-EX em T2. Fase 1; decisões D15.
- [ ] 4.5 [BR-RAM] Orçar memória por perfil. Implementar ou verificar a regra e registrar testes BR-RAM-OK e BR-RAM-EX em T2. Fase 1; decisões D15.
- [ ] 4.6 [BR-POOL] Reservar conexões administrativas. Implementar ou verificar a regra e registrar testes BR-POOL-OK e BR-POOL-EX em T2. Fase 1; decisões D15, D07.
- [ ] 4.7 [BR-IMG] Promover por digest. Implementar ou verificar a regra e registrar testes BR-IMG-OK e BR-IMG-EX em T2. Fase 1; decisões D15.
- [ ] 4.8 [BR-LOG] Preservar diagnóstico sanitizado. Implementar ou verificar a regra e registrar testes BR-LOG-OK e BR-LOG-EX em T2. Fase 1; decisões D15, D16.
- [ ] 4.9 [BR-PATH] Disparar CI por impacto. Implementar ou verificar a regra e registrar testes BR-PATH-OK e BR-PATH-EX em T0. Fase 1; decisões D17.
- [ ] 4.10 [BR-SKIP] Distinguir omissão de sucesso. Implementar ou verificar a regra e registrar testes BR-SKIP-OK e BR-SKIP-EX em T0. Fase 1; decisões D17.
- [ ] 4.11 [BR-VACUUM] Controlar churn de filas e tabelas. Implementar ou verificar a regra e registrar testes BR-VACUUM-OK e BR-VACUUM-EX em T2. Fase 1; decisões D15, D16.
- [ ] 4.12 [BR-WAL] Dimensionar checkpoints e WAL. Implementar ou verificar a regra e registrar testes BR-WAL-OK e BR-WAL-EX em T2. Fase 1; decisões D15, D16.

- [ ] 4.13 [BR-PROFILE] Declarar catálogo de capacidades por variante e perfil. Provar BR-PROFILE-OK e BR-PROFILE-EX em T0. Fase 1; decisões D15.

- [ ] 4.14 [BR-CIREF] Preservar checks herdados do fork. Provar BR-CIREF-OK e BR-CIREF-EX em T0. Fase 1; decisões D17.

- [ ] 4.15 [BR-CISTEPS] Expor etapas e diagnóstico da CI. Provar BR-CISTEPS-OK e BR-CISTEPS-EX em T0. Fase 1; decisões D15, D16, D17.
- [ ] 4.16 [BR-CICACHE] Reutilizar cache reprodutível. Provar BR-CICACHE-OK e BR-CICACHE-EX em T2. Fase 1; decisões D15, D17.
- [ ] 4.17 [BR-CILIMIT] Configurar duração e concorrência da CI. Provar BR-CILIMIT-OK e BR-CILIMIT-EX em T0. Fase 1; decisões D15, D17.
- [ ] 4.18 [BR-CIKVM] Homologar execução real em KVM. Provar BR-CIKVM-OK e BR-CIKVM-EX em T2. Fase 1; decisões D15, D17.

## 5. Encerramento

- [ ] 5.1 Atualizar documentação de escopo, registrar resultados por requisito e executar `openspec validate harden-pg18-distribution --strict --no-interactive`.
