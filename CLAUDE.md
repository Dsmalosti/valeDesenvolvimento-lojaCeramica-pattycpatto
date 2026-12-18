# Loja Patty C Patto: regras para o Claude

Loja de cerâmica artesanal da Patricia (biojoias e utilitários). Flask + SQLAlchemy, templates Jinja.
Backend e GitHub: Diogo. Design, front e integração: Adauto com o Claude.

## Fluxo

- Uma tela ou um assunto por branch: `front-NN-<tela>` ou `back-NN-<assunto>`, empilhadas (cada uma sai da anterior).
- PR para o Diogo. Nunca push na `main`, nunca `--force` em branch que já está no GitHub.
- Toda linha alterada no backend leva `# [<branch>] ...` dizendo o que era antes. Não apagar código do Diogo sem combinar.
- Toda branch `back-*` leva `docs/mudancas/<branch>.md`. Atualizar `docs/Log-Branches.md` e `docs/ROADMAP-LANCAMENTO.md`.
- Parar e perguntar antes de: dependência nova, migration, mudança de modelo, config de produção, segredo.
- Nunca commitar `.env`, banco, uploads, `.pyc`. Commit em português.
- Responder ao Adauto em português do Brasil.

## Identidade

- Cores: verde-água #6E9A93, azul petróleo #4E7282, caramelo #C28A5C, off-white #F4F0E8, marrom café #3B3230 (tokens em `static/css/style.css`).
- Títulos em Libre Caslon Display, texto em Hanken Grotesk (arquivos em `static/fonts/`).
- Detalhe da marca: a faixa de plaquinhas de teste de esmalte (`.testes`, macro `testes()`).
- Painel da Patricia: linguagem simples, ações grandes, nada técnico na tela.

## Rodar

```
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
flask seed-demo        # usa DEMO_ADMIN_EMAIL e DEMO_ADMIN_PASSWORD do .env
python run.py
pytest -q
```
