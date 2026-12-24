# back-28-paginas-legais

## O que mudou

Três páginas novas: `/privacidade`, `/termos` e `/trocas`. **Sem migration e sem dependência nova.** Os textos são rascunhos e aparecem assim até a aprovação (`docs/TEXTOS-LEGAIS.md`).

| Onde | Antes | Agora |
|---|---|---|
| Rodapé | sem regras nem quem vende | links das três páginas e, quando preenchidos, nome, documento, endereço e e-mail |
| Cadastro e fechamento | nenhum aviso | aviso com links, junto do botão |
| Pedido pago, enviado ou entregue | só "Falar com a Patricia" | também "Desistir, trocar ou devolver", já com o número do pedido |
| E-mail de pagamento confirmado | sem as condições | prazo de desistência e links |
| Crédito das fotos no rodapé | mostrava um caminho de pasta | "Unsplash e Pexels" |

No backend: três rotas em `app/blueprints/shop/routes.py` e seis dados novos em `config.py` > `LOJA`, lidos do servidor. Vazios, a página mostra "falta: ..." em vez de inventar.

Os prazos do texto vêm da configuração (`DIAS_PARA_POSTAR` e `MINUTOS_PARA_PAGAR`), para não ficarem diferentes do que o site faz.

## Como foi testado

- 281 testes, 14 novos em `tests/test_paginas_legais.py`. Um deles falha se o site ganhar um cookie que a página não conta.
- Smoke de todas as rotas sem falhas.
- Navegador em 390 e 1440 px: as três páginas, rodapé, cadastro, fechamento e pedido aprovado. Sem erro no console e sem rolagem lateral.
- Artigos citados conferidos no texto do Planalto.

## Como revisar

`git diff origin/back-27-seguranca..origin/back-28-paginas-legais`

## Riscos

- **Não publicar o site de verdade com "Rascunho" ou "falta:" aparecendo.**
- O site não tem botão para apagar conta. O pedido chega pela Patricia e é feito no banco.
- A desistência abre o WhatsApp. O advogado precisa dizer se basta.
