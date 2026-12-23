# back-17-frete-e-dados-de-entrega

## O que mudou e por quê

O frete era inventado no navegador e não entrava no total: a Patricia pagaria a etiqueta do bolso.
Faltava também o CPF, que os Correios exigem na declaração de conteúdo.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/services/shipping_service.py` | não existia | calcula o frete: `fake` (inventado) ou `superfrete` (real) |
| `app/models/order.py` | total só das peças | + `customer_cpf`, `customer_phone`, `shipping_service`, `shipping_days`, `shipping_cents`; `total_cents` agora inclui o frete, e `items_cents` é só das peças |
| `app/blueprints/checkout/routes.py` | pedido sem frete | só cria o pedido com uma entrega calculada; nova rota `POST /checkout/frete` |
| `app/blueprints/checkout/forms.py` | | CPF (com conferência dos dígitos), celular e entrega |
| `mercadopago_gateway.py` | cobrava só as peças | o frete vai como mais um item da cobrança |
| `metrics_service.py` | somava `total_cents` | "Vendas" desconta o frete, porque ele paga a etiqueta |
| Painel | | o pedido mostra CPF, celular (abre o WhatsApp), entrega paga, peso e medidas; a lista de peças avisa quais estão sem peso |
| `main.js` | valores inventados | mostra o que o servidor calculou, na sacola e no checkout |

## Migration (combinada com o Adauto)

`b17f0e4c92d1`: só **acrescenta** 5 colunas em `orders`. Pedidos antigos ficam com frete 0 e sem CPF.

```
flask db upgrade     # aplica
flask db downgrade   # desfaz (apaga CPF, celular e frete gravados nessas colunas)
```

Nenhuma dependência nova: a consulta usa a `urllib`, que já vem no Python.

## Segurança

- O navegador só manda o CEP e qual entrega foi escolhida. O preço sai sempre do servidor.
- A cotação fica guardada na sessão por 30 minutos e só vale para o mesmo CEP e a mesma sacola.
- O token da SuperFrete fica no `.env`, nunca no site.
- CPF é dado pessoal: aparece só no painel. Precisa entrar na política de privacidade (back-27).

## Para ligar o frete real

No `.env` de produção: `SUPERFRETE_TOKEN` (a Patricia gera na conta dela), `SUPERFRETE_CONTATO` e `LOJA_CEP`.
Em produção o padrão já é `superfrete`. Sem token, o site avisa que não deu para calcular, em vez de inventar um preço.

## Como foi testado

- 124 testes (`tests/test_frete.py` é novo), smoke de rotas e migration subindo e descendo numa cópia do banco.
- Navegador em 320, 390, 820 e 1440 px: o total da tela é igual ao cobrado; CPF errado; voltar da peça; internet fora.
- **Não testado com a SuperFrete de verdade**, porque ainda não há conta. A resposta simulada segue a documentação dela.

## Como revisar

`git diff origin/back-16-endereco-e-previa..origin/back-17-frete-e-dados-de-entrega`

## Riscos

- Peça sem peso e medidas usa uma caixa padrão (700 g, 12 × 18 × 22 cm). O frete pode sair errado até ela preencher.
- O envio vai sem seguro (valor declarado). Para cerâmica, vale decidir com a Patricia.
- Mini Envios pode sair mais barato para biojoias. Está desligado; liga com `SUPERFRETE_SERVICOS=1,2,17`.
