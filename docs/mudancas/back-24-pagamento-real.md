# back-24-pagamento-real

## O que mudou e por quê

O código do Mercado Pago já existia, mas nunca rodou com dinheiro. Esta branch corrige as falhas que apareceriam na primeira venda. **Sem migration e sem dependência nova.**

| Antes | Agora |
|---|---|
| Valia a situação do último aviso: um cartão recusado que chegasse atrasado apagava o Pix aprovado | a situação sai do conjunto de pagamentos do pedido |
| O valor pago não era conferido | só libera se valor e moeda batem |
| Duas pessoas podiam pagar a última peça | a peça fica guardada por 60 minutos para quem está pagando |
| Dinheiro devolvido, e o pedido continuava "Pago" | se ainda não foi enviado, é cancelado e a peça volta ao estoque |
| Se o Mercado Pago falhasse, página de erro com a sacola já vazia | aviso e botão para tentar de novo |
| Quem fechasse a página não tinha como voltar a pagar | botão na página do pedido, com o mesmo link |
| Aviso perdido, pedido parado para sempre | a página do pedido e o painel perguntam ao Mercado Pago |
| Resposta inteira guardada no banco, com CPF, e-mail e cartão | só o resumo: número, situação, valor e meio |
| Com `PAYMENT_PROVIDER` vazio, o site de verdade aprovaria tudo de graça | o pagamento simulado é bloqueado em produção |
| Marcar "Pago" à mão não baixava o estoque | baixa, e cancelar devolve |
| Referência era só o número do pedido | número mais um trecho sorteado |

Também: `flask conferir-mercadopago`, `docs/MERCADO-PAGO.md`, boleto desligado e aviso na tela "Hoje" para pagamentos que precisam de decisão.

## Como foi testado

- 194 testes, 22 novos em `tests/test_pagamento.py`, com respostas no formato da documentação.
- No navegador, em 390 e 1440 px, com um Mercado Pago de mentira: recusado, tentar de novo, aprovado e avisos no painel. Console limpo.
- Smoke de rotas sem falhas.
- **Não testado com o Mercado Pago de verdade:** falta o token de teste.

## Como revisar

`git diff origin/back-23-etiqueta-no-painel..origin/back-24-pagamento-real`

Olhar com calma: `payment_service.py` (`_situacao`), `order_service.py` (`_mudar`, `conferir_estoque`) e a assinatura em `mercadopago_gateway.py`.

## Riscos

- Alguém pode prender peças abrindo pedidos sem pagar. Elas voltam em 60 minutos. O limite de tentativas entra na back-27.
- Cartão em análise pode ser aprovado depois do prazo, com a peça já vendida. O estoque fica negativo, a loja mostra "Esgotada" e o painel avisa.
- Pedido enviado e depois marcado como cancelado devolve a peça ao estoque. Se ela não voltou, a Patricia corrige na peça.
- Pagamentos antigos com a referência só numérica não são reconhecidos. Não existe nenhum, porque a loja nunca cobrou.
