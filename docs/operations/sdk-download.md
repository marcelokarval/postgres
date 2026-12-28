# Download do gerador dos SDKs

<!-- impact: contracts -->

O comando `python3 examples/fastapi/sdk/generate.py` usa o OpenAPI Generator CLI 7.14.0 e valida o SHA-256 fixado no script antes de executar o JAR. O caminho padrão do cache é `/tmp/openapi-generator-cli-7.14.0.jar`; `OPENAPI_GENERATOR_JAR` permite escolher outro caminho. Um arquivo existente também precisa corresponder ao checksum; em caso de divergência o comando falha. Remova ou substitua o arquivo inválido após investigar a origem e execute novamente.

O download usa Maven Central (`repo.maven.apache.org`) e, após esgotar as tentativas por falhas transitórias, tenta o endpoint alternativo do Maven Central (`repo1.maven.org`). Em cada endpoint são feitas no máximo três tentativas para HTTP 429, 500, 502, 503 e 504, além de timeout e erros de conexão. Entre tentativas, o atraso exponencial começa em um segundo; `Retry-After`, em segundos ou data HTTP, é respeitado com teto de dez segundos. Erros HTTP permanentes encerram a execução imediatamente. Conteúdo com checksum incorreto falha imediatamente, sem usar o arquivo ou trocar de endpoint.

O arquivo baixado só é publicado no cache após a verificação, por substituição atômica no mesmo diretório. A execução exige acesso de escrita ao diretório de destino e Java. Para validar a lógica sem rede ou esperas reais, execute `python3 -m unittest discover -s examples/fastapi/tests -p test_sdk_download.py`.
