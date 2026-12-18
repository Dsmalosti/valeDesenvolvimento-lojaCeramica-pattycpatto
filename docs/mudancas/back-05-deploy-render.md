# back-05-deploy-render

## O que mudou e por quê

O site só abria no computador do Adauto. Esta branch prepara uma demonstração grátis no Render.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `config.py` | `development`, `testing` e `production` | novo ambiente `demo`: cookies seguros, sem debug, pagamento simulado, SQLite próprio (`instance/demo.db`) |
| `app/__init__.py` | nada específico | só em `demo`: recusa subir com a `SECRET_KEY` padrão (ela está no repositório público), cria a pasta `instance` e manda `noindex` |
| `requirements.txt` | sem servidor de produção | `gunicorn==27.0.1`, que não é instalado no Windows |
| `render.yaml`, `.python-version` | não existiam | receita do Render e Python 3.13 |
| `base.html` | sem aviso | faixa "Site de demonstração", só em `demo` |
| `style.css` | o logo ficava oval no celular (defeito da front-04) | logo redondo; abaixo de 380 px o subtítulo some para caber |

Nenhuma mudança de banco ou migration. `development` e `production` continuam iguais.

## Como foi testado

- `pytest`: 29 passando (4 novos em `tests/test_demo.py`). Smoke de rotas sem falhas.
- Cópia limpa do projeto, sem `.env` e sem banco: `flask db upgrade`, `flask seed-demo` e o reinício funcionam.
- Navegador em 390 e 1440 px: home, compra inteira com pagamento simulado e painel. Topo e menu também em 360 px. Console sem erros.
- Os pacotes têm versão para Linux com Python 3.13.

**Não testado:** o gunicorn rodando (ele não funciona no Windows) e a publicação no Render. No teste local foi usado o servidor do Flask sem debug.

## Como revisar

`git diff origin/main..origin/back-05-deploy-render`

## Riscos

- O painel fica acessível na internet e o login ainda não tem limite de tentativas. Use senha forte; os dados são só de exemplo.
- Quem visitar pode digitar dados reais no checkout, apesar da faixa. Eles somem quando o servidor reinicia.
- Para tirar do ar: apagar o serviço no Render.
