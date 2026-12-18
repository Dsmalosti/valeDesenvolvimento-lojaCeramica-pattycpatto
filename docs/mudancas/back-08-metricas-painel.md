# back-08-metricas-painel

## O que mudou e por quê

O painel ganhou a tela **Vendas** (`/admin/vendas`), para a Patricia decidir o que produzir, o que divulgar e
quem chamar. Só lê o que o banco já guarda: **sem migration, sem campo novo e sem dependência nova.**

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/services/metrics_service.py` | não existia | todas as contas da tela |
| `app/blueprints/admin/routes.py` | sem tela de vendas | rota `admin.metrics`, só para admin |
| `app/templates/admin/metrics.html` | não existia | a tela |
| `app/templates/admin/base_admin.html` | menu sem "Vendas" | link "Vendas" depois de "Pedidos" |
| `app/static/css/admin.css` | | estilos da tela nova |
| `app/cli.py` (só a demonstração) | 3 pedidos de exemplo, todos de hoje | 6 pedidos espalhados em 40 dias e peças "à venda há 75 dias" |

A tela "Hoje" não mudou.

## Como cada número é calculado

- **Venda** é pedido pago, enviado ou entregue. Pendente, cancelado e pagamento devolvido não contam.
- **Data da venda** é a data do pedido, porque o banco não guarda o dia do pagamento.
- **Vendido no mês:** vira à meia-noite de São Paulo. Compara com o mesmo trecho do mês anterior
  (dia 1 até o mesmo dia e hora), para o começo do mês não parecer sempre ruim.
- **Valor médio:** total do mês dividido pelos pedidos pagos do mês.
- **Não pagos:** últimos 30 dias, um por cliente. Fica fora quem comprou depois e quem fechou há menos de
  1 hora (ainda pode estar pagando). Por isso pode ser menor que "Aguardando pagamento" da tela "Hoje", que conta todos.
- **Mais vendidas e categorias:** últimos 90 dias.
- **Peças paradas:** à venda, com estoque, 60 dias ou mais sem vender (ou desde o cadastro, se nunca vendeu).
- **Clientes que voltaram:** duas compras ou mais com o mesmo e-mail.

Os prazos são as constantes no topo de `metrics_service.py`.

## Como foi testado

- `pytest`: 45 passando (14 novos em `tests/test_metricas.py`: virada do mês, mês mais curto, janeiro,
  cancelado, devolvido, loja vazia, acesso só de admin).
- Smoke de rotas sem falhas: visitante e cliente são barrados em `/admin/vendas`.
- Navegador em 360, 390, 768, 1024 e 1440 px: sem erro no console, sem rolagem para o lado, linhas clicáveis abrindo.

**Não testado:** em Postgres (os testes usam SQLite) e em celular de verdade.

## Como revisar

`git diff origin/front-07-ritmo-saindo-do-forno..origin/back-08-metricas-painel`

## Riscos

- Devolução feita fora do Mercado Pago só sai da conta se a Patricia marcar o pedido como cancelado.
- Os exemplos novos só aparecem em um banco de demonstração criado do zero.
