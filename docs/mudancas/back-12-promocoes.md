# back-12-promocoes

## O que mudou e por quê

A Patricia precisa criar promoções no painel, e a cliente precisa achá-las na loja. Antes cada peça tinha um preço só.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/models/promotion.py` | não existia | tabela `promotions` (nome, desconto, começo e fim) e `promotion_products` (quais peças) |
| `app/models/product.py` | só `price_cents` | `promo` (promoção que vale hoje) e `final_cents` (preço que a cliente paga) |
| `app/services/promotion_service.py` | não existia | listar, salvar e excluir |
| `cart_service.py`, `order_service.py` | cobravam `price_cents` | cobram `final_cents` |
| `app/blueprints/admin/` | | telas `/admin/promocoes`, com criar, editar e excluir |
| `app/blueprints/shop/routes.py` | | página `/promocoes` |
| `app/utils/datas.py` | a constante `FUSO` ficava no `metrics_service.py` | `FUSO` e `hoje()`, usados pelas duas telas |
| Templates da loja | preço cheio | em promoção: preço cheio riscado, preço novo e selo com o desconto |

## Banco de dados (migration, com OK do Adauto em 19/12/2026)

`8c2d51f0a7b3_promocoes.py` **cria duas tabelas e não altera nenhuma das que existem**. Sem dependência nova.

Depois de baixar a branch, rode `flask db upgrade`. Sem isso, toda página com peça dá erro ("no such table").
Para voltar atrás: `flask db downgrade 4f80425b00be` (apaga só as promoções).

## Regras

- O preço cheio da peça nunca é alterado. O desconto é calculado na hora, no servidor.
- Começa e termina sozinha, no horário de São Paulo. O último dia vale inteiro.
- Peça em duas promoções: vale o maior desconto, sem somar.
- Desconto de 1 a 90%. Arredonda para o centavo mais perto.
- O pedido guarda o preço pago: acabar ou excluir a promoção não muda pedido antigo.
- Vale o preço do momento em que o pedido é criado. Se a promoção acabar com a peça na sacola, ela volta ao preço cheio.

## Como foi testado

- `pytest`: 85 passando (25 novos em `tests/test_promocoes.py`), incluindo sacola, pedido e valor enviado ao pagamento.
- Migration numa cópia do banco: subir, voltar e subir de novo, sem perder registro; e num banco novo, do zero.
- Navegador em 390 e 1440 px, com CSRF ligado: criar, ver na loja, pôr na sacola, finalizar, clique curto não exclui, segurar exclui.
- Smoke de rotas sem falhas; visitante e cliente não entram nas telas novas.

**Não testado:** Postgres, celular de verdade e Mercado Pago real.

## Como revisar

`git diff origin/back-11-demo-sem-aviso..origin/back-12-promocoes`

Comece por `product.py` (`promo` e `final_cents`): é de onde sai o valor cobrado.

## Riscos

- Código novo com banco sem a migration derruba a loja. No deploy, `flask db upgrade` vem antes de ligar o site.
- Não há limite de uso nem cupom: o desconto vale para todo mundo, em qualquer quantidade.
