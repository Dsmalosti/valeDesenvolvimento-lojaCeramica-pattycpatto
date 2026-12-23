# back-18-compra-aprovada

## O que mudou e por quê

Pedido do Adauto: comemorar a compra quando a pessoa volta do pagamento, como as lojas grandes fazem, com a cara da Patricia.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `checkout/result.html` | texto simples, que prometia um e-mail que o site ainda não envia | tela "Compra aprovada" com animação, peças compradas e próximos passos |
| `style.css` | | a animação, em CSS puro (bloco `[back-18]`) |
| `main.js` | a pessoa precisava recarregar a página | com o pagamento pendente, a página confere sozinha a cada 4 segundos, por até 10 minutos |
| `checkout/routes.py` | quem trocasse o número no endereço via nome e total de outro pedido | os dados só aparecem para quem comprou e para a Patricia |

**A animação:** o esmalte escorre, o disco de cerâmica mergulha e ganha o "certo", e as plaquinhas de esmalte se espalham e pousam.
Dura menos de 3 segundos, toca uma vez por pedido e não aparece para quem usa "reduzir movimento".

## Quem vê o quê

O navegador que fez a compra fica lembrado na sessão (`session["pedidos"]`). Cliente logada vê os próprios pedidos e a Patricia vê todos.
Outra pessoa vê só o número e a situação do pedido. Não bloqueamos a página porque o app do banco pode abrir a volta do Pix em outro navegador.

Sem migration e sem dependência nova.

## Como foi testado

- 127 testes (`tests/test_compra_aprovada.py` é novo) e smoke de rotas.
- Navegador em 320, 390, 820 e 1440 px, com a animação conferida em 7 momentos, sem erro no console.
- Página aberta como pendente mudou sozinha quando o pagamento simulado foi aprovado.
- **Não testado** com o Mercado Pago de verdade nem em iPhone real.

## Como revisar

`git diff origin/back-17-frete-e-dados-de-entrega..origin/back-18-compra-aprovada`

## Riscos

- A confirmação depende do aviso (webhook) do Mercado Pago. Se ele falhar, a tela continua em "aguardando pagamento".
- Quando o pedido passa para "enviado", esta página mostra só a situação. O acompanhamento completo vem na branch de rastreio.
