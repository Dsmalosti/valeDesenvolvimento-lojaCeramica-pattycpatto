# Patty C Patto: Cerâmica Artesanal

Loja da Patricia (@ceramicapattycpatto): biojoias e utilitários de cerâmica, com painel para ela cadastrar peças e cuidar dos pedidos.
Backend Flask (Diogo), front em templates Jinja. Cliente indicada pela Julia (Malosti): **não copiar o visual da Malosti**.

Este arquivo fica na raiz do repositório e é lido sozinho pelo Claude Code em toda sessão.
Ele diz COMO trabalhar. O QUE fazer está em `docs/ROADMAP-LANCAMENTO.md`, que é a fonte de verdade do progresso.

## Quem é quem

- **Adauto** (dono do projeto, júnior): faz o design e o front com o Claude, implementa backend quando combinado e faz a manutenção depois. Explique o que está fazendo e por quê: ele está aprendendo. Responder sempre em português do Brasil.
- **Diogo** (dono do backend e do GitHub): revisa cada branch e aprova o merge. Nada vai pra `main` sem o OK dele.
- **Patricia** (cliente, não técnica): aprova design e textos; usa o painel no dia a dia. Falar com ela por telas, prints e demo.

## Onde estão as coisas

| O quê | Caminho |
|---|---|
| Repositório | `C:\Users\Adauto Netto\Documents\GitHub\valeDesenvolvimento-lojaCeramica-pattycpatto` (este); GitHub `Dsmalosti/valeDesenvolvimento-lojaCeramica-pattycpatto` |
| Proposta | `C:\Users\Adauto Netto\Downloads\Proposta-Loja-Ceramica-Patricia.pdf` (R$ 1.800, 45 a 60 dias) |
| Fotos enviadas pelo Diogo | `Downloads\fundo-offwhite` (biojoias da Patricia) e `Downloads\imagens-pexels` (processo). Convertidas em `app/static/img/demo/` |
| Contrato dos templates | `docs/TEMPLATES.md` (variáveis que cada página recebe) |
| Progresso | `docs/ROADMAP-LANCAMENTO.md`, `docs/Log-Branches.md`, `docs/mudancas/<branch>.md` |
| Status e decisões | Obsidian: `Projetos/Patty C Patto/Status.md` e `Decisões/` |
| Componentes reaproveitáveis | `kit-claude/componentes/` (busca, menu, abas, slider, segurar para confirmar, painel...) |

## Regras de trabalho (obrigatórias)

1. **Uma tela ou um assunto por branch.** Nomes: `front-NN-<tela>` (só front) e `back-NN-<assunto>` (mexe no backend). Cada branch sai da anterior e vira um PR para o Diogo, na ordem.
2. **Só passa pra próxima quando a atual está 100%**: testes passando, smoke de rotas igual ou melhor que a `main`, doc escrito, commit e push feitos.
3. **Toda branch que mexe no backend** leva `docs/mudancas/<branch>.md` (o que mudou, por quê, como era antes, como foi testado, como revisar com `git diff`, riscos). Toda linha alterada no backend leva `# [<branch>] ...` explicando o que era antes. Nada do Diogo é apagado sem combinar.
4. **Pare e pergunte ao Adauto antes de**: dependência nova ou removida (`requirements.txt`), migration, mudança de modelo do banco, apagar arquivo do Diogo, config de produção ou segredo. Explique em português simples o que muda e o risco.
5. **Nunca**: push na `main`, `--force` em branch que já está no GitHub, commitar `.env`, banco, uploads, senha ou token, `.pyc` ou `__pycache__`.
6. **Não inventar ferramenta**: Flask, Jinja, CSS e JS puros. Nada de framework de front.
7. **Código limpo e comentado** em português: o Adauto mantém depois. Commit em português, dizendo o quê e por quê.
8. **Ao terminar cada branch**, atualize `docs/ROADMAP-LANCAMENTO.md` e `docs/Log-Branches.md`, e o `Status.md` no Obsidian.
9. **Push recusado (403)**: o Adauto precisa ser colaborador com escrita (GitHub > Settings > Collaborators, pelo Diogo). Até lá, os commits ficam locais.

## Skills (usar sempre)

Globais em `~/.claude/skills/` (fonte: `kit-claude/skills-proprias/`). Cópia versionada em `docs/skills-claude/`: se a skill não aparecer na sessão, copie `docs/skills-claude/<nome>/` para `.claude/skills/<nome>/`.

- `central`: no começo de cada pedido, para escolher skill, agente e modelo; grava as lições quando o Adauto corrige algo.
- `vale-fluxo-de-projeto`: as fases do projeto, da proposta à entrega.
- `saas-qa-release`: antes de todo push com tela. Rotas por perfil (visitante, cliente, admin), Playwright em 390 px com toque e 1440 px, console limpo, prints abertos e olhados. A seção 6 dela (entrega pelo Drive) NÃO vale aqui: aqui a entrega é branch + PR.
- `saas-flask-seguranca`: em toda branch `back-*` e antes do lançamento (CSRF, login, logout por POST, webhook do pagamento, segredos, LGPD).
- `saas-interacoes-mobile`: quando a tela tiver popup, gaveta, arrastar, linha clicável ou transição.
- `auditoria-qualidade-web`: antes do lançamento, depois do deploy e a cada mudança grande de visual ou peso.
- `design-taste-frontend` e `impeccable`: ao criar ou polir tela; a direção já escolhida está em `docs/mudancas/back-01-base-vitrine.md` e no Obsidian.

Se uma skill não estiver disponível, avise o Adauto em vez de seguir sem ela.

## Marca

- Cores: verde-água `#6E9A93`, azul petróleo `#4E7282`, caramelo `#C28A5C`, off-white `#F4F0E8`, marrom café `#3B3230` (tokens em `static/css/style.css`).
- Fontes: Libre Caslon Display (títulos) e Hanken Grotesk (texto), em `static/fonts/`.
- Detalhe da marca: a faixa de plaquinhas de teste de esmalte (macro `testes()`).
- Imagens sempre em WebP, abaixo de 300 KB (`static/img/demo/`, créditos em `CREDITOS.md`).
- Contatos: WhatsApp +55 11 98782-7888 · Instagram @ceramicapattycpatto (em `config.py` > `LOJA`).
- Painel: linguagem simples, botões grandes, nada técnico na tela. Ações perigosas pedem "segurar para confirmar".

## Funil

Home → loja (abas Biojoias e Utilitários) → peça → sacola → checkout. Biojoias vêm primeiro (é o foco do Instagram dela).
O WhatsApp fica sempre à mão (botão flutuante e bloco "Fale com a Patricia").

## Testes

- Rodar Python com `PYTHONDONTWRITEBYTECODE=1`. Banco de teste: SQLite descartável, nunca o banco real.
- `pytest -q` antes de cada commit. Smoke de todas as rotas GET por perfil.
- Demo local: `flask seed-demo` (usa `DEMO_ADMIN_EMAIL` e `DEMO_ADMIN_PASSWORD` do `.env`) e `python run.py`.
- E-mail de teste: use domínio comum (ex.: `example.com`); o validador recusa `.local` e `.test`.

## Pendências conhecidas

- Horário, cidade, nomes, preços e estoque das peças são provisórios (a Patricia vai confirmar). Falta o logo em arquivo.
- Fotos dos utilitários e da mesa são de banco de imagens até chegarem as dela.
- Frete na sacola é de demonstração; SuperFrete, Mercado Pago real, e-mail e área da cliente com rastreio estão no roadmap.
- Logout ainda é GET; uploads precisam de storage externo se o deploy tiver disco efêmero.

## Formato do resumo ao fim de cada branch

Nome da branch, link do PR, o que mudou (3 a 5 linhas), resultado dos testes, o que precisa de decisão do Adauto ou do Diogo. Sem jargão desnecessário.
