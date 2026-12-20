<!-- impact: contracts -->
# SDKs do snapshot FastAPI (2A)

A fonte HTTP é `examples/fastapi/openapi.json`. `examples/fastapi/scripts/sdk.sh --write` gera Python, TypeScript e Dart com OpenAPI Generator 7.14.0; sem argumentos, regenera em diretório temporário e falha se qualquer fonte divergir. O jar é conferido por SHA-256. Código gerado não deve ser corrigido manualmente. Java e acesso ao Maven são necessários na primeira execução; `OPENAPI_GENERATOR_JAR` pode apontar para o jar cujo hash consta no gerador.

O gerador extrai um template do jar e aplica uma alteração determinística, com verificação de ocorrência única: no Dart, campos obrigatórios anuláveis devem estar presentes, mas podem ser null. O restante do template é o original. Fontes e metadados necessários são versionados; build e dependências não são.

Execute `examples/fastapi/scripts/test-sdks.sh` com Python 3, Java, Node/npm, Dart, curl e acesso às fontes de pacotes. O script cria venv e diretório temporário, verifica drift, compila Python e TypeScript strict (TypeScript 5.8.3), restaura o lock Dart, analisa Dart e inicia instâncias isoladas do mock nas portas locais 18761 e 18762. Caso o cache Dart esteja previamente preparado, `SDK_DART_PUB_OFFLINE=1` usa-o offline. As instalações de dependências Python e JS exigem rede ou cache. Dart deve estar no PATH.

O smoke por linguagem cobre recurso visível, null, lista vazia, duas páginas sem duplicatas, 202 simulado com Location e consulta da operação, além de envelopes 404 e 503. O Dart roda com assertions habilitadas e verifica obrigatório ausente, null válido e enumeração desconhecida. A verificação de drift também foi exercitada com alteração temporária em fonte gerada, seguida de restauração.

Evidência local: snapshot SHA-256 `c0b747d41fbe1ce0f1a4c621eebdd899c6d9be022316880005b181d0e7378d88`, OpenAPI Generator 7.14.0 SHA-256 `e03186835022ca02da4aa95e3967b6a3b6d44c2e5f7606e6d5c22466f519c757`, Java 21.0.13.1, Python 3.12.16, Node 24.24.0, Dart 3.14.4. O comando integrado passou com cache Dart offline; esse cache local apresentou aviso de hashes após transposição entre espelhos, portanto a restauração online do lock ainda precisa de verificação independente. `dart analyze` apontou dois warnings upstream sobre `unawaited_return_in_try_block`.

Os geradores expõem erros HTTP como exceções com status e corpo JSON; não convertem automaticamente os corpos no modelo `Error`. A versão Dart gerada representa ausência e null de `ItemCreate.metadata` igualmente e os serializa como null; não serve como prova de distinção desses estados. A validação de presença Dart é feita por assertions e não substitui validação de produção. O mock não valida PostgreSQL nem operação durável: o 202 é simulado e a integração real permanece pendente.
