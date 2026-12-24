# back-26-area-da-cliente

## O que mudou e por quê

As telas de entrar e de criar conta prometiam "acompanhe seus pedidos e o código de rastreio", mas essa área não existia: o ícone de pessoa só servia para sair. Agora existe. **Sem migration e sem dependência nova.**

| Arquivo | O que faz | Antes |
|---|---|---|
| `app/blueprints/auth/routes.py` | `/conta/` lista os pedidos da conta | não existia |
| | depois de entrar, volta para a página que pediu o login (`?next=`) ou vai para os pedidos | sempre a Home ou o painel |
| | compra feita sem conta passa para a conta | ficava solta |
| `app/templates/checkout/result.html` | pedido enviado, entregue ou cancelado mostra rastreio, etapas, peças e endereço | só "Situação: Enviado" |
| `app/blueprints/checkout/` | a próxima compra vem com CPF, celular e endereço da última | só nome e e-mail |
| `app/templates/base.html` | o ícone de pessoa abre "Meus pedidos"; o Sair fica lá dentro | o ícone saía da conta |
| `app/utils/` | filtro `data_hora`, no horário de Brasília | o painel mostrava 3 horas a mais |

## Quem pode ver o quê

- A lista só traz pedidos com o `user_id` da pessoa. A página do pedido continua com a regra da back-18: quem não é dono vê só a situação.
- **Compra sem conta** só passa para a conta quando foi feita no mesmo navegador **e** com o mesmo e-mail. O e-mail sozinho não basta, porque o site não confirma o e-mail no cadastro: qualquer um poderia criar conta com o de outra pessoa e ver o endereço dela.
- Ao sair, os pedidos daquele navegador são esquecidos, e as páginas da conta e do fechamento não ficam guardadas para o botão "voltar".
- O `?next=` só aceita caminho deste site, para um link falso não levar a outro endereço.

## Como foi testado

- 237 testes, 20 novos em `tests/test_area_cliente.py`.
- Um teste da back-18 foi atualizado: ele proibia a palavra "e-mail" na tela de compra aprovada, de quando a loja não mandava nenhum. Agora proíbe só a promessa de aviso com o envio desligado.
- Navegador em 390 e 1440 px: comprar sem conta, criar a conta, comprar de novo com os dados preenchidos, receber o rastreio pelo painel, copiar o código, entregar, cancelar e sair. Console limpo.
- Smoke de rotas sem falhas.

## Como revisar

`git diff origin/back-25-emails..origin/back-26-area-da-cliente`

## Riscos

- Quem comprou sem conta em outro aparelho não vê o pedido na lista. A tela manda falar com a Patricia.
- O link dos Correios abre a página de rastreio, e a pessoa cola o código.
- Sair da conta ainda é um link (GET). Vira botão com proteção na back-27.
- CPF e endereço da última compra aparecem no fechamento para quem está com a conta aberta. Isso entra na política de privacidade.
