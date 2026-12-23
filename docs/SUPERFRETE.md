# SuperFrete: como ligar na loja

Documentação oficial lida em 23/12/2026: <https://superfrete.readme.io/reference/primeiros-passos>. A API é gratuita, sem mensalidade.

## O que já está pronto

- Cálculo do frete no fechamento (PAC e SEDEX), somado à cobrança.
- CPF, celular e endereço da compradora no pedido, que a etiqueta exige.
- Peso e medidas da caixa no cadastro de cada peça.

Hoje a loja usa valores inventados (`SHIPPING_PROVIDER=fake`), até existir a conta da Patricia no site.

## Ligar o frete de verdade

1. A Patricia entra na conta dela em <https://web.superfrete.com/#/integrations>, clica em **Integrar** em Desenvolvedores e depois em **Confirmar**. O token aparece na tela.
2. O token vai direto para as variáveis do servidor. **Ele dá acesso à conta e ao saldo dela:** não mandar por WhatsApp ou e-mail, nem colocar no GitHub. O melhor é fazer juntos, numa chamada.
3. Preencher as variáveis:

| Variável | Valor |
|---|---|
| `SHIPPING_PROVIDER` | `superfrete` |
| `SUPERFRETE_TOKEN` | o token |
| `SUPERFRETE_CONTATO` | e-mail técnico da Vale (a SuperFrete exige) |
| `LOJA_CEP` | CEP de onde os pacotes saem |

4. Rodar `flask conferir-superfrete`. Ele diz o que falta, mostra o saldo e calcula um frete de exemplo. Não cria nem paga nada.

Para testar antes, há um ambiente de teste com outro token: <https://sandbox.superfrete.com/#/integrations>, com `SUPERFRETE_URL=https://sandbox.superfrete.com`. As etiquetas de lá não valem para postar.

## Etiqueta pelo painel (back-23)

1. No pedido pago, a Patricia clica em **Gerar etiqueta**. Nada é cobrado.
2. Ela clica em **Pagar na SuperFrete** e paga na conta dela, como já faz.
3. De volta ao painel, clica em **Já paguei, buscar etiqueta** e depois em **Imprimir etiqueta**.
4. Quando o pacote é postado ou entregue, o pedido muda sozinho. Se os avisos não estiverem ligados, o botão **Atualizar** faz isso.

Para funcionar, preencher também quem envia, que vai impresso na etiqueta: `REMETENTE_NOME` (com sobrenome), `REMETENTE_RUA`, `REMETENTE_NUMERO`, `REMETENTE_COMPLEMENTO`, `REMETENTE_BAIRRO`, `REMETENTE_CIDADE`, `REMETENTE_ESTADO` e, se quiser, `REMETENTE_DOCUMENTO` (vazio usa o da conta).

### Ligar os avisos automáticos

Com o site já no endereço definitivo e `BASE_URL` preenchida, rodar **uma vez** `flask ligar-avisos-superfrete`. Ele mostra o segredo, que vai em `SUPERFRETE_WEBHOOK_SECRET` no servidor.

### Limites de hoje

- Pedido antigo, ou que a SuperFrete divide em mais de uma caixa: a etiqueta é feita por fora e o código colado no painel.
- Sai com declaração de conteúdo e sem seguro.
- Para cancelar uma etiqueta, usar a SuperFrete e depois clicar em **Atualizar**.
