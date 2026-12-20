# Policy

Preencha tabela, operação, papéis, fonte de identidade autenticada e vínculo com tenant. Defina `USING` para visibilidade e `WITH CHECK` para novas linhas conforme operação. Prove com papel sujeito a RLS: leitura e escrita permitidas no próprio tenant; negação entre tenants, identidade ausente e tentativa de trocar tenant. Teste também owners e papéis privilegiados que podem contornar RLS. Nenhuma expressão genérica substitui o contrato de identidade do projeto.

## Exemplo sintético

Para uma tabela fictícia `app.pedido` com `tenant_id`, uma policy de leitura pode comparar `tenant_id` com a identidade autenticada fornecida pelo projeto. O teste cria pedidos fictícios dos tenants A e B: o papel de A vê o pedido A e não vê o pedido B; sem identidade, não vê nenhum. Para escrita, teste também `WITH CHECK` negando inserir ou transferir um pedido para B. A função concreta de identidade e os privilégios devem ser definidos no contrato do projeto antes da aplicação.
