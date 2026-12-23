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

## Etiqueta pelo painel (ainda não feita)

A API permite o caminho completo:

1. No pedido pago, a Patricia clica em **Gerar etiqueta**. O site manda remetente, destinatário, peças e caixa (`POST /api/v0/cart`), e a etiqueta nasce "aguardando pagamento".
2. Ela paga na SuperFrete, como já faz. Também dá para pagar pelo site com o saldo dela (`POST /api/v0/checkout`), mas aí um clique gasta dinheiro.
3. Depois de paga, o painel mostra **Imprimir etiqueta** (`POST /api/v0/tag/print`) e guarda o código de rastreio.
4. A SuperFrete avisa o site quando o pacote é postado e entregue (webhook assinado), e a situação do pedido muda sozinha.

O que isso exige:

- **Migration:** guardar no pedido o número da etiqueta, a situação e o código de rastreio, e o endereço em campos separados (hoje é um texto só). Sem o número guardado, um segundo clique criaria outra etiqueta.
- **Limites da etiqueta:** nome com sobrenome até 50 letras, rua até 50, complemento até 20. O fechamento precisa avisar a compradora.
- **Dados do remetente:** nome completo, endereço e CPF ou CNPJ da Patricia.
- **Contrato:** a proposta deixou a etiqueta pelo painel fora desta etapa.

Enquanto não existe, a Patricia copia os dados do pedido no painel e gera a etiqueta na SuperFrete.
