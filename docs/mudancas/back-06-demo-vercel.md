# back-06-demo-vercel

## O que mudou e por quê

O Render estava sem espaço, então a demonstração foi para a Vercel. Lá o código é só leitura: só dá para
gravar na pasta temporária.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `config.py` | demo com banco em `instance/` e fotos em `static/uploads` | se existir `DEMO_PASTA`, os dois vão para ela; sem ela, igual a antes |
| `app/__init__.py` | criava sempre `instance/` | na demo com `DEMO_PASTA`, cria essa pasta e serve as fotos dela no mesmo endereço de sempre |
| `index.py` | não existia | entrada da Vercel: cria o banco e as peças de exemplo ao ligar |
| `vercel.json` | não existia | projeto Flask, servidor em São Paulo |
| `.vercelignore` | não existia | sobe só `app/`, `config.py`, `index.py`, `requirements.txt` e a versão do Python |

Sem dependência nova, sem migration. `development`, `production` e a demo do Render continuam iguais.

## Como foi testado

- `pytest`: 31 passando (2 novos em `tests/test_demo_vercel.py`).
- Local, pela entrada da Vercel: compra, painel e nenhum arquivo gravado fora da pasta temporária.
- Lista de envio conferida com arquivos-isca (`.env`, banco, prints, uploads): todos ficaram de fora.
- No ar, em 390 e 1440 px: home, loja, Nossa história, sacola, login e compra inteira. Sem imagem quebrada
  nem erro no console. `/.env` e `/config.py` dão 404, e o painel pede login.

**Não testado no ar:** o painel por dentro, porque ele está trancado até alguém definir a senha.

## Como revisar

`git diff origin/main..origin/back-06-demo-vercel`

## Riscos

- Cada cópia do site tem o próprio banco: pedidos podem repetir número ou sumir (detalhes em `docs/DEPLOY-VERCEL.md`).
- O login ainda não tem limite de tentativas. Com o painel trancado o risco é baixo; ao abrir, usar senha forte.
