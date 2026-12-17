# Loja Cerâmica Pat

Loja online de cerâmica em Flask, com painel administrativo e pagamento online.

## Rodando localmente

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
flask db init && flask db migrate -m "inicial" && flask db upgrade
flask create-admin voce@email.com uma-senha-forte
flask run
```

Com `PAYMENT_PROVIDER=fake` o checkout abre uma página de pagamento simulado.
Para usar o Mercado Pago, preencha `MERCADOPAGO_ACCESS_TOKEN` e `MERCADOPAGO_WEBHOOK_SECRET`
e troque para `PAYMENT_PROVIDER=mercadopago`. O webhook precisa de URL pública
(`BASE_URL`), por exemplo via ngrok em desenvolvimento.

Testes: `pytest`

## Estrutura

```
loja-ceramica/
├── run.py                  # ponto de entrada (flask run)
├── config.py               # configs por ambiente (dev/test/prod)
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py         # create_app(): registra extensões e blueprints
│   ├── extensions.py       # db, migrate, login_manager, csrf
│   ├── cli.py              # comando "flask create-admin"
│   ├── models/             # tabelas: User, Category, Product, Order, OrderItem, Payment
│   ├── services/           # regras de negócio (sem request/HTML)
│   │   ├── product_service.py
│   │   ├── cart_service.py
│   │   ├── order_service.py
│   │   ├── payment_service.py      # orquestra cobrança + webhook
│   │   └── payments/               # um adaptador por gateway
│   │       ├── base.py             # interface PaymentGateway
│   │       ├── fake.py             # gateway de desenvolvimento
│   │       └── mercadopago_gateway.py
│   ├── blueprints/         # rotas finas, agrupadas por área
│   │   ├── shop/           # vitrine e página de produto      (/)
│   │   ├── cart/           # carrinho                         (/carrinho)
│   │   ├── checkout/       # dados do cliente → pagamento     (/checkout)
│   │   ├── auth/           # login/cadastro                   (/conta)
│   │   ├── admin/          # painel administrativo            (/admin)
│   │   └── payments/       # webhook do gateway               (/pagamentos)
│   ├── utils/              # admin_required, filtro |brl
│   ├── templates/          # uma pasta por blueprint + base.html
│   └── static/             # css, js, img, uploads de produtos
└── tests/
```

## Por que blueprints e services

- **Blueprints**: a loja tem áreas bem separadas (vitrine, carrinho, checkout, conta,
  admin, webhooks). Cada uma com seu prefixo de URL e regras de acesso — o admin
  inteiro fica atrás de `admin_required`, e o webhook fica fora do CSRF.
- **Services**: pagamento online é a parte mais sensível. Manter a lógica fora das rotas
  permite: trocar de gateway sem mexer nas rotas, testar o fluxo de compra sem HTTP,
  e garantir regras como "só baixa estoque quando o gateway confirma o pagamento"
  num lugar só (`OrderService.mark_paid`).

## Regras de pagamento já aplicadas

- Preços guardados em centavos (inteiros).
- Pedido nasce `pending`; só vira `paid` via webhook verificado, nunca pela URL de retorno.
- Webhook do Mercado Pago valida a assinatura `x-signature` e consulta o status real na API.
- Estoque baixa uma única vez, na confirmação do pagamento.
