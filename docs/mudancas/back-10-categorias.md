# back-10-categorias

## O que mudou e por quê

A Patricia já criava categorias, mas não editava nem excluía, e o menu do site tinha "Biojoias" e "Utilitários"
escritos à mão: categoria nova só aparecia nas abas da loja.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/services/category_service.py` | não existia | criar, renomear e excluir, com as validações |
| `app/blueprints/admin/routes.py` | só criava; nome repetido dava erro 500 | avisa nome repetido; rotas para editar e excluir |
| `app/blueprints/admin/forms.py` | `CategoryForm` sem limite de tamanho | até 80 letras; novo `CategoryDeleteForm` |
| `app/blueprints/shop/routes.py` | categorias em ordem alfabética | em ordem de criação; categoria que não existe leva para `/loja` |
| `app/__init__.py` | | `categorias_loja()` disponível em todos os templates |
| Templates da loja | duas categorias fixas | categorias do banco no menu, rodapé, início e abas |

Sem migration e sem dependência nova.

## Regras

- **Excluir não apaga peça.** Ela escolhe a categoria que recebe as peças, ou nenhuma (continuam à venda em "Todas").
  O botão é "segurar para excluir".
- **Renomear não muda o endereço** (`?categoria=...`), para links já enviados continuarem valendo.
- **Menu do topo no computador:** mostra as 3 primeiras, para caber. As abas, o menu do celular e o rodapé mostram todas.
- **Categoria sem peça** também aparece, com o aviso de que as primeiras peças chegam em breve.
- O texto de apresentação, os cuidados e o fundo das fotos de Biojoias e Utilitários continuam ligados ao endereço delas.
  Categoria nova não mostra "Cuidados", para não prometer lava-louças numa peça que não pode.

## Como foi testado

- `pytest`: 60 passando (15 novos em `tests/test_categorias.py`).
- Navegador em 390 e 1440 px, com CSRF ligado: criar, ver na loja, renomear, clique curto não exclui, segurar exclui.
- Smoke de rotas sem falhas; visitante e cliente não entram na edição.

**Não testado:** Postgres e celular de verdade.

## Como revisar

`git diff origin/front-09-loja-duas-colunas..origin/back-10-categorias`

## Riscos

- Excluir categoria não tem desfazer: é preciso criar de novo e reclassificar as peças.
