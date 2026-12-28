<!-- impact: ddl -->
# Prova nativa de instalação atômica em PG18

`scripts/test-atomic-pg18.py` executa dois testes com PostgreSQL 18 nativo genérico e duas migrations sintéticas, além do bootstrap real. São necessários Python com psycopg 3 e os executáveis `initdb` e `pg_ctl` da versão 18 no `PATH`; execute como usuário sem privilégios de root:

```bash
python3 scripts/test-atomic-pg18.py -v
```

O teste inicializa seu próprio cluster em diretório temporário, verifica a versão do servidor e cria dois bancos exclusivos. Ele escolhe uma porta dinâmica, usa somente TCP `127.0.0.1`, desabilita sockets Unix e limita o acesso ao loopback e usa SCRAM-SHA-256 com senha efêmera gerada para cada execução. A senha é passada ao `initdb` por arquivo temporário restrito e às conexões em memória; o arquivo é removido após a inicialização. Não aceita parâmetro de destino e remove variáveis `PG*` herdadas antes de carregar o driver e nos processos filhos. Para ao terminar e remove o cluster e o arquivo temporário da migration, inclusive em falhas normais. A porta pode ser tomada por outro processo entre a escolha e a inicialização; nesse caso o teste falha sem usar esse servidor. Interrupções abruptas como `SIGKILL` podem exigir limpeza manual dos recursos temporários da própria execução.

Na prova de rollback, um trigger rejeita a inserção da segunda migration no ledger atômico após a execução do DDL e a escrita no ledger legado, antes do commit. O teste verifica que os efeitos e registros da primeira permanecem, que os efeitos e registros da segunda são revertidos e que há uma tentativa falha separada. Depois remove o trigger, retoma e reaplica, conferindo os efeitos, caminhos e checksums de todos os arquivos nos dois registros de sucesso e a preservação da tentativa.

Na prova de concorrência, dois processos chegam ao lock mantido pelo coordenador antes de sua liberação. Ambos concluem e o teste verifica os efeitos esperados das duas migrations, uma entrada em cada ledger por arquivo e nenhuma tentativa falha; uma reaplicação mantém esses resultados. A fixture contém o bootstrap e duas migrations e não representa a instalação integral do manifesto de produção, extensões opcionais, falha abrupta de processo ou recuperação de operações não transacionais. Estes testes não comprovam a execução no fork Karval nem o digest da distribuição e, portanto, não constituem evidência T2. Não alteram os critérios ou o status das demais tarefas OpenSpec. Veja os detalhes e limites da prova em [commit e retomada](atomic20.md) e a prova de retenção de domínio em [domain20](domain20.md), quando integrada ao runner.
