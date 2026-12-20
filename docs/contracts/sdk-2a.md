<!-- impact: contracts -->
# SDKs do snapshot FastAPI (2A)

A fonte HTTP é `examples/fastapi/openapi.json`. `examples/fastapi/scripts/sdk.sh --write` gera Python, TypeScript e Dart com OpenAPI Generator 7.14.0; sem argumentos regenera em diretório temporário e falha se qualquer fonte divergir. O jar é conferido por SHA-256. Código gerado não deve ser corrigido manualmente. Java e acesso ao Maven são necessários na primeira execução, ou `OPENAPI_GENERATOR_JAR` pode apontar para o jar cujo hash consta no gerador.

O teste integrado será executado com `examples/fastapi/scripts/test-sdks.sh`; exige Python, Java, Node/npm, Dart, acesso a pacotes nas primeiras instalações e as dependências Python indicadas no próprio script. Ele inicia mock local isolado: não valida PostgreSQL nem operação durável. O 202 é simulado e a prova real permanece pendente.

Os geradores expõem respostas de erro HTTP como exceções com status e corpo JSON; não convertem automaticamente esses corpos no modelo `Error`. Os clientes usam modelos gerados do snapshot, mas a validação dinâmica e a distinção entre omissão e null dependem do gerador e da linguagem. Não há alegação de conclusão das provas de integração real.
