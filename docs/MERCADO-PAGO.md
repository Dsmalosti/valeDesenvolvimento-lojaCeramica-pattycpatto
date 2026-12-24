# Mercado Pago: como ligar na loja

Documentação lida em 23/12/2026: [avisos de pagamento](https://www.mercadopago.com.br/developers/pt/docs/checkout-pro-preferences/payment-notifications) e [compras de teste](https://www.mercadopago.com.br/developers/pt/docs/checkout-pro-preferences/integration-test/test-purchases).

A compradora paga com Pix ou cartão na página do Mercado Pago. O dinheiro cai na conta da Patricia e não passa pela Vale. Os dados do cartão não passam pelo site.

## 1. Testar, sem dinheiro de verdade

1. Em [Suas integrações](https://www.mercadopago.com.br/developers/panel/app), criar uma aplicação do tipo **Checkout Pro**.
2. Copiar o **Access Token de teste**. Em **Contas de teste**, pegar o usuário e a senha do comprador de teste.
3. No `.env` do computador: `PAYMENT_PROVIDER=mercadopago` e `MERCADOPAGO_ACCESS_TOKEN=` com o token de teste.
4. Rodar `flask conferir-mercadopago`. Deve dizer "Conta de TESTE". No computador ele também acusa falta de segredo e de `https`, e isso é esperado.
5. Numa janela anônima, entrar no Mercado Pago com o comprador de teste e comprar na loja. Os cartões de teste estão na documentação. O nome no cartão decide o resultado: `APRO` aprova, `OTHE` recusa, `CONT` fica pendente.

No computador o Mercado Pago não consegue avisar o site. A página do pedido pergunta sozinha, e o painel tem o botão **Conferir no Mercado Pago**.

O Pix de teste fica pendente. Só uma compra real, de valor baixo, prova o Pix até o fim.

## 2. Ligar de verdade

Com o site no endereço definitivo:

1. A conta é **no nome da Patricia**, verificada por ela. Fazer junto com ela, numa chamada: o Access Token dá acesso à conta. Não mandar por WhatsApp ou e-mail, nem colocar no GitHub.
2. Em **Webhooks > Configurar notificação**, no modo produção: endereço `https://<site>/pagamentos/webhook`, evento **Pagamentos**. Copiar a chave secreta.
3. No servidor: `PAYMENT_PROVIDER=mercadopago`, `MERCADOPAGO_ACCESS_TOKEN` (produção), `MERCADOPAGO_WEBHOOK_SECRET` e `BASE_URL=https://<site>`.
4. Rodar `flask conferir-mercadopago`: tudo `[ok]` e "Conta REAL".
5. Fazer uma compra real de valor baixo com Pix e outra com cartão, e devolver as duas pelo Mercado Pago.

## Como a loja se comporta

| Situação | O que acontece |
|---|---|
| Compradora foi para o pagamento | a peça fica guardada por `MINUTOS_PARA_PAGAR` (60). Depois, o link e o Pix vencem |
| Cartão recusado | a página avisa e oferece "Tentar de novo" |
| Pagamento aprovado, com o valor certo | o pedido vira "Pago" e o estoque baixa |
| Valor diferente do pedido | o pedido **não** é liberado, e o painel avisa |
| Dinheiro devolvido ou contestado antes do envio | o pedido é cancelado e a peça volta para a loja |
| Dinheiro devolvido depois do envio | o pedido fica como está, e o pagamento aparece como devolvido |
| Pagou duas vezes, peça vendida a mais, pedido já cancelado | aviso na tela **Hoje** e no pedido |

A devolução é feita pela Patricia, no Mercado Pago. O site não movimenta dinheiro.

Boleto está desligado, porque leva dias para compensar. O parcelamento segue o que estiver na conta dela.
