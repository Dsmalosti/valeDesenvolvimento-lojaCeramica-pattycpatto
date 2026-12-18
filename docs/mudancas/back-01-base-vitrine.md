# back-01-base-vitrine

Sai de: `main` (6fd2bf5). Primeira branch da loja da Patty C Patto.

## O que mudou e por quê

Esta branch monta a vitrine e o painel com a identidade da Patricia, para mostrar à cliente junto com a proposta.
Nenhuma tabela, coluna ou dependência nova. Nenhuma migration.

### Backend (cada linha alterada leva `# [back-01-base-vitrine]`)

| Arquivo | Mudança | Como era antes |
|---|---|---|
| `config.py` | `LOJA`: nome, Instagram, WhatsApp (pode vir de `LOJA_WHATSAPP`), horário e cidade | não existia; os templates não tinham os contatos |
| `app/__init__.py` | context processor também entrega `loja`; registra o filtro `status_pedido` | só `cart_count` |
| `app/utils/filters.py` | `status_pedido()`: pending → "Aguardando pagamento", paid → "Pago, a preparar" etc. | status aparecia em inglês |
| `app/blueprints/shop/routes.py` | rotas novas `/loja` (filtro por categoria e busca `q`) e `/sobre`; produto recebe `related` (até 3 da mesma categoria) | só `/` e `/produto/<slug>`; `/` continua igual |
| `app/blueprints/admin/routes.py` | opções de status em português; painel recebe `low_stock` (peças ativas com estoque ≤ 2) | status em inglês |
| `app/blueprints/*/forms.py` | mensagens de validação em português | mensagens padrão do WTForms, em inglês ("Invalid email address.") |
| `app/cli.py` | comando novo `flask seed-demo` (só desenvolvimento) | só `create-admin`, que continua igual |

`flask seed-demo` lê `DEMO_ADMIN_EMAIL` e `DEMO_ADMIN_PASSWORD` do `.env` (ou `--admin-email`/`--admin-password`),
cria as tabelas se faltarem, as categorias Biojoias e Utilitários, 20 peças com foto e 3 pedidos de exemplo.
Recusa rodar com `FLASK_ENV=production`.

### Front

- `base.html` novo: topo com busca, menu do celular, rodapé com Instagram/WhatsApp/horário/cidade e botão flutuante do WhatsApp.
- Páginas novas: `shop/catalog.html` (loja com abas Biojoias/Utilitários), `shop/about.html` (Nossa história).
- Home, produto, sacola, checkout, login e cadastro refeitos na identidade (cores da proposta, Libre Caslon + Hanken Grotesk, fontes no próprio site).
- Painel com casco próprio (`admin/base_admin.html`, `admin.css`, `admin.js`): "Hoje", peças, ficha da peça com prévia da foto, pedidos com filtro, categorias.
- Transições do arquivo de referência: busca que abre, menu que nasce do botão, botão ímã, abas com pílula, skeleton que revela a foto, botão que vira barra de progresso, segurar para desativar, toggle que estica, slider com balão ("O tempo de uma peça").

### Fotos

- Biojoias: fotos das peças da Patricia (`static/img/demo/joia-*.webp`).
- Processo: Pexels; utilitários e mesa: Unsplash. Créditos e licenças em `static/img/demo/CREDITOS.md`.
- Todas em WebP abaixo de 200 KB.

## Como foi testado

- `pytest`: 12 testes passando (3 antigos + 9 novos em `tests/test_vitrine.py`: páginas públicas, filtro e busca da loja, contatos no rodapé, erro de login em português, painel só para admin, status em português, seed-demo e a trava de produção).
- Navegador (1440 px e 375 px): home, loja, biojoias, produto, pôr na sacola, sacola, login, painel (hoje, peças, ficha da peça, pedidos, detalhe do pedido, categorias), menu do painel no celular.
- Não testado: Safari de verdade (iPhone), pagamento real, envio de e-mail.

## Como revisar

```
git diff origin/main..origin/back-01-base-vitrine -- '*.py'
```

Para ver rodando: `flask seed-demo` (com `DEMO_ADMIN_EMAIL` e `DEMO_ADMIN_PASSWORD` no `.env`) e `python run.py`.

## Riscos

- Busca da loja filtra em Python (carrega as peças ativas). Com poucas dezenas de peças não pesa; se passar de algumas centenas, trocar por filtro no banco.
- Horário, cidade, nomes e preços das peças são exemplos: confirmar com a Patricia antes do lançamento.
- Sair da conta ainda é link GET (como era). Deve virar POST com `session.clear()` numa branch de segurança.
- Frete na sacola é de demonstração (valores fixos, com aviso na tela). SuperFrete entra numa branch própria.
