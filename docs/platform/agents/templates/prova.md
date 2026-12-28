# Prova por cenário

- Requisito e cenário: preencher
- SHA do código testado, digest, versão e ambiente: preencher
- Nível: T0 / T1 / T2; pré-requisitos e dados sintéticos: preencher
- Comando reproduzível: preencher
- Esperado / observado: preencher
- Resultado: PASS / FAIL / BLOCKED; motivo e responsável se bloqueado: preencher
- Autor; revisor técnico e semântico independentes, modelo/esforço, SHA e parecer: preencher

Documentação revisada não implica PASS funcional. Repetir provas e pareceres afetados após mudança relevante; não encerrar com prova ou revisão ausente.

## Exemplo sintético

- Cenário: consulta de pedido inexistente retorna lista vazia.
- Nível e ambiente: T0, fixture local fictícia; SHA e versão a registrar na execução.
- Comando: `python3 -m unittest tests.test_pedido` (ilustrativo).
- Esperado: lista vazia. Observado: ainda não executado.
- Resultado: BLOCKED; responsável e revisão independente pendentes. Este exemplo não é evidência de execução.
