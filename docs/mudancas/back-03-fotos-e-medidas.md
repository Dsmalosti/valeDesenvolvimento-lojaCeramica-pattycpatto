# back-03-fotos-e-medidas

Sai da `main` (depois do PR #2). Mexe no modelo do banco e cria a primeira migration do projeto.
Aprovado pelo Adauto antes de começar: iniciar as migrations e colocar fotos, peso e medidas na mesma branch.

## O que mudou e por quê

| Onde | Antes | Agora | Por quê |
|---|---|---|---|
| `migrations/` (novo) | Flask-Migrate instalado, mas sem pasta; tabelas criadas por `db.create_all()` | `flask db init` feito; duas migrations: `6261328a5b74 estado inicial` (o banco como era na `main`) e `4f80425b00be fotos e medidas da peca` | Mudar o banco sem apagar os dados; vai ser obrigatório em produção |
| `models/product.py` | `Product.image` era a única foto | Nova tabela `product_images` (`ProductImage`: `product_id`, `filename`, `position`); `Product.images` em ordem; `Product.photos` (lista de arquivos). `Product.image` **continua** e passa a guardar a capa | A Patricia precisa mostrar a peça de vários ângulos. Manter `image` evita mexer na vitrine, sacola, checkout e painel |
| `models/product.py` | — | `weight_g`, `height_cm`, `width_cm`, `length_cm` (inteiros, opcionais) | O frete da SuperFrete (próxima branch) precisa do peso e das medidas da caixa |
| `services/product_service.py` | `save(product, data, image_file)` trocava a foto | `save(product, data, image_files)` acrescenta fotos no fim da galeria (até 8); `set_cover` e `remove_image`; `_reordenar` copia a capa para `product.image` | Uma regra só para a capa, em um lugar |
| `blueprints/admin/forms.py` | `image = FileField` | `fotos = MultipleFileField` + os 4 campos de medida | Enviar várias fotos de uma vez |
| `blueprints/admin/routes.py` | — | `POST /admin/produtos/<id>/fotos/<foto_id>/capa` e `/remover` | A foto é buscada junto com a peça: id de foto de outra peça dá 404 |
| `cli.py` (`seed-demo`) | Só `prod.image` | A foto também entra na galeria; medidas de exemplo por categoria (provisórias) | A demo ficar igual ao que o painel faz |
| `templates/admin/products/form.html`, `admin.css`, `admin.js` | Uma caixa de foto | Galeria com selo "Capa", "Usar como capa", "Segure para remover"; caixa "+ Mais fotos" com prévia; bloco de peso e medidas | Painel simples para a Patricia |
| `templates/shop/product.html` | Foto da peça + foto fixa do ateliê | Todas as fotos da peça (no celular, faixa que se arrasta). Com uma foto só, a do ateliê continua como segunda | — |

Detalhes do `admin.js`:
- Antes de enviar, cada foto é reduzida no navegador para WebP de até 1600 px (cerca de 50 a 200 KB). Foto de celular tem 3 a 5 MB e o servidor aceita 5 MB **por envio** (`MAX_CONTENT_LENGTH`, não mexi). Se o total passar disso, a tela avisa e não envia. Sem JavaScript o envio funciona com os arquivos originais.
- O "segurar para confirmar" aceita botão fora do formulário (`form="id"`) e textos próprios (`data-segura`, `data-feito`).

## Como atualizar um banco que já existe

O banco foi criado pelo `create_all`, então ele não sabe em que migration está. Uma vez só:

```
flask db stamp 6261328a5b74
flask db upgrade
```

Banco novo: `flask db upgrade` (e depois `flask seed-demo`, se for demo). A migration copia a foto atual de cada peça para a galeria, então nenhuma peça fica sem foto.

## Como foi testado

- `pytest -q`: 25 passando (13 novos em `tests/test_fotos.py`: várias fotos, capa, remover, foto de outra peça dá 404, limite de 8, formato errado, peso e medidas, página da peça, ficha do painel).
- Smoke de rotas: sem falhas.
- Migration numa cópia do banco local: `stamp` + `upgrade` (20 peças com foto → 20 fotos na galeria), `downgrade` e `upgrade` de novo sem erro.
- Playwright, servidor numa cópia do banco, 390 px com toque e 1440 px: escolher 3 fotos (viraram WebP de 41 a 107 KB), salvar, trocar a capa, segurar para remover, página da peça com as fotos; sem rolagem lateral; console sem erros.

## Como revisar

```
git diff origin/main..origin/back-03-fotos-e-medidas
```

Começar por `app/models/product.py`, `migrations/versions/4f80425b00be_fotos_e_medidas_da_peca.py` e `app/services/product_service.py`.

## Riscos e pendências

- **Produção:** o deploy precisa rodar `flask db upgrade`. Se o banco de produção já existir criado pelo `create_all`, rodar antes `flask db stamp 6261328a5b74`.
- Foto removida da galeria **continua no disco** (`static/uploads/products`). É de propósito (desfazer é reenviar), mas um dia precisa de limpeza. Com disco efêmero no deploy, as fotos somem de qualquer jeito: storage externo continua pendente.
- Nada de redimensionar no servidor: precisaria do Pillow (dependência nova). Quem não tem JavaScript envia a foto como está.
- Peso e medidas são da peça **embalada** e são opcionais. A branch do frete precisa decidir o que fazer com peça sem medida (usar um padrão por categoria, por exemplo).
- Medidas da demo (80 g, 4×11×16 cm nas biojoias; 700 g, 12×18×22 cm nos utilitários) são inventadas: a Patricia confirma.
