# E-mails da loja: como ligar

O envio usa o [Resend](https://resend.com/docs/api-reference/emails/send-email). Documentação lida em 23/12/2026. Preço e limites: [resend.com/pricing](https://resend.com/pricing).

## Os cinco e-mails

| E-mail | Para quem | Quando sai | Texto |
|---|---|---|---|
| Conta criada | compradora | ao criar a conta | `app/templates/emails/conta.html` |
| Trocar a senha | compradora | em "Esqueci minha senha" | `senha.html` |
| Pagamento confirmado | compradora | quando o pedido vira "Pago" | `pago.html` |
| Pacote a caminho | compradora | quando o pedido vira "Enviado", ou quando o código de rastreio chega depois | `enviado.html` |
| Nova venda | Patricia | quando o Mercado Pago confirma o pagamento | `venda.html` |

O visual comum está em `_base.html`, e o botão e a lista de peças em `_partes.html`.

## No computador

Com `EMAIL_PROVIDER=fake`, nada é enviado. Cada e-mail vira um arquivo em `instance/emails`, que abre no navegador.

## Ligar de verdade

Precisa do domínio da loja.

1. Criar a conta no Resend e cadastrar o domínio. Ele mostra registros de DNS para colar onde o domínio foi comprado.
2. Esperar o domínio aparecer como confirmado e criar uma chave só com permissão de envio.
3. No servidor: `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, `EMAIL_REMETENTE` (ex.: `pedidos@dominio-da-loja`), `LOJA_EMAIL` (o e-mail da Patricia) e `BASE_URL=https://dominio-da-loja`.
4. Rodar `flask conferir-email --para seu-email` e ver se chegou, também no spam.

A chave dá acesso ao envio em nome da loja. Não mandar por mensagem nem colocar no GitHub.

## Se um e-mail falhar

A venda continua normal, e o erro vai para o registro do servidor sem o endereço da pessoa. No pedido, a Patricia pode usar "Mandar a confirmação de novo" ou "Mandar o rastreio de novo".
