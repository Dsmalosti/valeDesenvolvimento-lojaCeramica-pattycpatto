# Contrato entre backend e front (templates)

Regra de ouro para não dar conflito no Git:

- **Front (templates e visual):** só mexe em `app/templates/` e `app/static/`.
- **Backend:** só mexe em `app/*.py`, `app/blueprints/`, `app/services/`, `config.py`, `migrations/`.

Se o front precisar de uma variável nova numa página, pede ao backend e esta lista é atualizada no mesmo PR.

## Disponível em qualquer template

| Uso | O que faz |
|---|---|
| `{{ valor_em_centavos \| brl }}` | `8900` vira `R$ 89,00` |
| `{{ pedido.status \| status_pedido }}` | `paid` vira `Pago, a preparar` (lista em `app/utils/filters.py`) |
| `loja` | Dados da loja (`config.py` > `LOJA`): `.nome`, `.subtitulo`, `.instagram`, `.whatsapp` (só números, para `wa.me`), `.whatsapp_exibicao`, `.horario`, `.cidade`; e, vazios até a Patricia informar, `.nome_legal`, `.documento`, `.endereco`, `.email`, `.hospedagem`, `.textos_aprovados` (back-28) |
| `cart_count` | Quantidade de itens na sacola (0 se vazia) |
| `maximo_por_peca` | Quantas unidades de cada peça cabem num pedido (5) |
| `current_user` | Usuário logado: `.is_authenticated`, `.name`, `.email`, `.is_admin` |
| `{{ csrf_token() }}` | Obrigatório em todo `<form method="post">`, num `<input type="hidden" name="csrf_token">` |

Preço: use sempre a macro `preco(produto)` ou `produto.final_cents` (já com o desconto). `price_cents` é o preço cheio.

Macros em `_macros.html`: `foto_url(produto)` (foto enviada ou a textura padrão), `cartao_peca(produto)`, `testes(n)` (faixa de plaquinhas de esmalte).
Campos de formulário: `_form_macros.html`.

Mensagens de aviso: o backend usa `flash(texto)` (sem categoria); o `base.html` e o `admin/base_admin.html` já mostram.

## Páginas da loja

| Rota | Endpoint | Template | Variáveis |
|---|---|---|---|
| `/` | `shop.index` | `shop/index.html` | `products` (ativas, das mais novas para as mais antigas), `categories` |
| `/loja`, com `?categoria=<slug>` e `?q=<busca>` | `shop.catalog` | `shop/catalog.html` | `products`, `categories`, `current` (categoria ou `None`), `busca` |
| `/produto/<slug>` | `shop.product_detail` | `shop/product.html` | `product` (fotos em `product.photos`, a capa primeiro; `product.image` continua sendo a capa), `related` (até 3 da mesma categoria) |
| `/promocoes` | `shop.promotions` | `shop/promotions.html` | `grupos` (lista de `promo` e `products`, só as que estão no ar), `categories` |
| `/sobre` | `shop.about` | `shop/about.html` | (nenhuma) |
| `/privacidade`, `/termos` | `shop.privacy`, `shop.terms` | `legal/privacidade.html`, `legal/termos.html` | (nenhuma) |
| `/trocas`, com `?pedido=<número>` | `shop.returns` | `legal/trocas.html` | `pedido` (número ou `None`, vai na mensagem do WhatsApp) |
| `/carrinho/` | `cart.view` | `cart/cart.html` | `items`, `total_cents` |
| `POST /carrinho/adicionar/<id>` | `cart.add` | redireciona para a sacola | |
| `POST /carrinho/atualizar/<id>` | `cart.update` | redireciona para a sacola | campo `quantity` |
| `/checkout/` | `checkout.start` | `checkout/checkout.html` | `form` (`name`, `email`, `cpf`, `phone`, `shipping`, `cep`, `street`, `number`, `complement`, `district`, `city`, `state`), `items`, `total_cents` (só as peças), `opcoes` (entregas: `id`, `name`, `cents`, `days`), `escolhida`, `erro_frete`, `frete_demo` |
| `POST /checkout/frete` | `checkout.shipping_options` | `checkout/_frete.html` (só o pedaço) | campos `cep` e `escolhida`; recebe `opcoes`, `erro_frete`, `frete_demo` |
| `/checkout/pedido/<id>` | `checkout.result` | `checkout/result.html` | `order`, `meu` (se falso, não mostrar nome, peças nem valores), `recusado` (último pagamento não passou), `avisa_email` (o site manda e-mail?) |
| `/conta/` | `auth.account` | `auth/account.html` | `pedidos` (só os da conta, do mais novo para o mais antigo). Pede login; a Patricia vai para o painel |
| `/conta/entrar` | `auth.login` | `auth/login.html` | `form` (`email`, `password`) |
| `/conta/cadastro` | `auth.register` | `auth/register.html` | `form` (`name`, `email`, `password`) |
| `/conta/sair` | `auth.logout` | redireciona | só POST, com `csrf_token` (back-27) |

## Painel (`/admin`, só admin)

| Rota | Endpoint | Template | Variáveis |
|---|---|---|---|
| `/admin/` | `admin.dashboard` | `admin/dashboard.html` | `stats`, `recent` (últimos pedidos), `low_stock` (estoque ≤ 2), `atencao` (lista de pedido e aviso) |
| `/admin/vendas` | `admin.metrics` | `admin/metrics.html` | `m` (`mes`, `nao_pagos`, `mais_vendidas`, `paradas`, `categorias`, `voltaram`; ver `docs/mudancas/back-08-metricas-painel.md`) |
| `/admin/produtos` | `admin.products` | `admin/products/list.html` | `products` |
| `/admin/produtos/novo` e `/admin/produtos/<id>` | `admin.product_form` | `admin/products/form.html` | `form` (`name`, `description`, `price`, `stock`, `category_id`, `fotos` (várias), `weight_g`, `height_cm`, `width_cm`, `length_cm`, `is_active`), `product` (galeria em `product.images`, a primeira é a capa) |
| `POST /admin/produtos/<id>/fotos/<foto_id>/capa` | `admin.product_image_cover` | redireciona para a ficha | |
| `POST /admin/produtos/<id>/fotos/<foto_id>/remover` | `admin.product_image_delete` | redireciona para a ficha | |
| `POST /admin/produtos/<id>/desativar` | `admin.product_delete` (só desativa) | redireciona | |
| `/admin/categorias` | `admin.categories` | `admin/categories.html` | `form` (`name`), `categories` |
| `/admin/categorias/<id>` | `admin.category_form` | `admin/category_form.html` | `form` (`name`), `category`, `delete_form` (`destino`), `total` (peças, contando as desativadas) |
| `POST /admin/categorias/<id>/excluir` | `admin.category_delete` | redireciona para a lista | `destino`: id da categoria que recebe as peças, ou 0 |
| `/admin/promocoes` | `admin.promotions` | `admin/promotions.html` | `promotions` (cada uma com `status`: `no-ar`, `agendada` ou `encerrada`) |
| `/admin/promocoes/nova` e `/admin/promocoes/<id>` | `admin.promotion_form` | `admin/promotion_form.html` | `form` (`name`, `percent`, `starts_on`, `ends_on`, `product_ids`), `promo`, `products`, `categories` |
| `POST /admin/promocoes/<id>/excluir` | `admin.promotion_delete` | redireciona para a lista | |
| `/admin/pedidos` | `admin.orders` | `admin/orders.html` | `orders` |
| `/admin/pedidos/<id>` | `admin.order_detail` | `admin/order_detail.html` | `order`, `form` (`status`), `etiquetas` (LabelService, usado em `admin/_etiqueta.html`), `avisos` (textos do que resolver no pagamento), `emails` (EmailService) |
| `/admin/clientes` | `admin.customers` | `admin/customers.html` | `clientes` (cada uma com `nome`, `email`, `pedidos` e o número da `conta` ou de um `pedido`) |
| `/admin/clientes/conta/<id>` e `/admin/clientes/pedido/<id>` | `admin.customer` | `admin/customer.html` | `cliente` (`conta`, `email`, `nome`, `pedidos`, `de_outra_conta`), `impedimentos`, `na_garantia`. O POST com `confirmo` apaga os dados |

## E-mails e troca de senha (back-25)

- `auth/forgot.html`: `form`, `enviado`, `ativo`. `auth/reset.html`: `form`.
- `emails/*.html` recebem `loja`, `assunto`, `site` e, conforme o e-mail, `nome`, `order`, `link`, `a_mais`. Não recebem as variáveis das páginas (`cart_count`, `url_for`...). Ver `docs/EMAILS.md`.

## Área da cliente (back-26)

- Filtro `data_hora`: mostra a data no horário de Brasília (`{{ order.created_at|data_hora('%d/%m/%Y') }}`). Use sempre ele: o banco guarda em UTC.
- `/conta/entrar?next=/caminho` volta para a página depois do login. Só aceita caminho do próprio site.

## Segurança (back-27)

- Script escrito dentro da página precisa de `<script nonce="{{ nonce() }}">`. Sem isso, o navegador não roda. Prefira arquivo em `static/js/`. `onclick="..."` também não funciona.
- Imagem, script ou consulta de outro site só funciona se o endereço entrar na lista de `app/protecao.py`.
- `erro.html`: `titulo`, `texto`.
