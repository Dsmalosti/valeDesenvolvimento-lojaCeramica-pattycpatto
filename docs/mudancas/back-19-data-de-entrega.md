# back-19-data-de-entrega

## O que mudou e por quê

Ideia do Adauto, seguindo o Mercado Livre: o simulador de frete na sacola fazia a pessoa desistir cedo.
Agora o frete aparece no fechamento, junto do dia previsto de chegada e do total.

| Onde | Como era | Como ficou |
|---|---|---|
| Sacola | campo de CEP e botão "Calcular" | sem frete; avisa que a entrega entra no próximo passo |
| Forma de entrega | "PAC, até 6 dias úteis após o envio" | "Chega até segunda, 28/dez", com o serviço embaixo |
| Resumo | peças, entrega e total | peças, desconto da promoção, frete e total |
| Celular | botão no fim do formulário, longe do total | barra fixa embaixo com total, frete e botão |
| Compra aprovada | dias úteis | dia previsto de chegada |
| Painel | dias úteis | "Poste até..." e o dia que a cliente espera receber |

## Como a data é calculada

`app/utils/prazos.py`: dia da compra + dias para postar + prazo dos Correios, contando só dias úteis.
Pula fim de semana, feriados nacionais, Carnaval, Sexta-feira Santa e Corpus Christi.

`DIAS_PARA_POSTAR` fica no `.env` (padrão 3). **É um número provisório: a Patricia precisa confirmar.**

Sem migration e sem dependência nova.

## Por que o frete não fica escondido até o fim

Ele aparece ao lado de cada entrega, no resumo e na barra, sempre antes de pagar.
O Decreto 7.962/2013 pede que as despesas de entrega sejam informadas, e frete surpresa no último passo também faz desistir.

## Como foi testado

- 139 testes (`tests/test_data_de_entrega.py` é novo) e smoke de rotas.
- Compra inteira em 320, 390, 820 e 1440 px: total da tela igual ao cobrado, sem erro no console.
- Não testado com a SuperFrete real.

## Como revisar

`git diff origin/back-18-compra-aprovada..origin/back-19-data-de-entrega`

## Riscos

- A data é uma promessa à cliente. Se a Patricia demorar mais para postar, aumente `DIAS_PARA_POSTAR`.
- A data não é gravada: mudar `DIAS_PARA_POSTAR` muda também a data mostrada nos pedidos antigos.
- Feriados estaduais e municipais não entram na conta.
