# back-23-etiqueta-no-painel

## O que mudou e por quê

A Patricia já envia pela SuperFrete, copiando os dados à mão. Agora, no pedido pago, ela clica em **Gerar etiqueta**, paga na SuperFrete e imprime pelo painel. O rastreio entra sozinho. O Adauto aprovou a migration em 23/12/2026.

**O site nunca paga a etiqueta.** Ele só cria, consulta e imprime.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `migrations/versions/c23a7d5e8f04_...py` | não existia | seis colunas novas em `orders`, todas podendo ficar vazias |
| `app/models/order.py` | endereço só em texto | + endereço em campos, serviço, caixa, etiqueta, situação e rastreio |
| `app/services/label_service.py` | não existia | cria, atualiza e imprime a etiqueta, e confere os avisos |
| `app/services/shipping_service.py` | a caixa calculada era ignorada | guarda a caixa, porque a etiqueta tem de levar a mesma |
| `app/blueprints/admin/routes.py` | não existia | quatro rotas por POST, só para a dona da loja |
| `app/blueprints/envios/` | não existia | `POST /envios/webhook`, o aviso da SuperFrete |
| `app/blueprints/checkout/forms.py` | nome até 120 letras, rua até 150, complemento até 80 | limites da etiqueta: 50, 50 e 20; bairro e cidade até 50; nome com sobrenome |
| `app/cli.py` | não existia | `flask ligar-avisos-superfrete` |
| `config.py`, `.env.example` | não existia | `REMETENTE_*` e `SUPERFRETE_WEBHOOK_SECRET` |

## Segurança

- O aviso só vale com a assinatura certa (HMAC-SHA256). Sem segredo configurado, todos são recusados.
- O aviso não muda o pedido direto: o site pergunta a situação à SuperFrete.
- A situação só anda para a frente. Pedido cancelado ou não pago não muda sozinho.
- O botão de imprimir só abre endereço `https` de `superfrete.com`.
- O registro de erro não leva CPF nem endereço.
- Uma trava no pedido evita duas etiquetas com clique duplo (vale no Postgres; o SQLite ignora).

## Como foi testado

- 172 testes, com respostas no formato da documentação da SuperFrete.
- Migration num banco descartável com um pedido antigo: subiu, desceu e subiu de novo sem alterar o pedido.
- Compra e etiqueta inteiras no navegador, em 390 e 1440 px, com o console limpo. Smoke de rotas sem falhas.
- **Não testado com a SuperFrete de verdade:** falta o token da Patricia.

## Como revisar

`git diff c788e3c..origin/back-23-etiqueta-no-painel` (o PR vai para a `main` e leva também a 17 à 22, que tinham entrado na `back-16`)

## Riscos

- Rodar `flask db upgrade` antes de subir o código. Para voltar: `flask db downgrade b17f0e4c92d1`, que apaga os rastreios guardados.
- Pedidos antigos não têm o endereço em campos: neles, a Patricia faz a etiqueta por fora e cola o código.
- O envio sai com declaração de conteúdo e sem seguro. Se ela emitir nota fiscal ou quiser seguro, isso muda.
- Se a SuperFrete criar a etiqueta e a resposta se perder no caminho, um novo clique cria outra. A que sobrar fica sem pagar na conta dela.
- O CPF e o endereço da compradora passam a ir para a SuperFrete. A política de privacidade, que ainda não existe, precisa dizer isso.
