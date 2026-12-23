# back-20-banco-da-demo

## O que mudou e por quê

Na Vercel, cada servidor tinha o seu próprio banco temporário. Um pedido feito em um servidor não existia no outro,
e recarregar a tela do pedido dava "Not Found" em 3 de 7 compras testadas.

Agora a demonstração usa um Postgres grátis da Neon, em São Paulo, criado pela conta da Vale na Vercel com o OK do Adauto.
**Só a demonstração muda.** O desenvolvimento continua em SQLite, e o banco do site definitivo será outro.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `requirements.txt` | sem biblioteca de Postgres | **dependência nova:** `psycopg[binary]==3.3.10` (OK do Adauto) |
| `config.py` (`DemoConfig`) | sempre SQLite | usa a `DATABASE_URL` se ela for de Postgres; SQLite nela é ignorado |
| `app/demo.py` | não existia | prepara o banco quando o site liga |
| `index.py` | criava e preenchia o banco | só chama `app/demo.py` |
| `app/__init__.py` | foto que sumiu dava erro 404 | mostra a textura de argila (só na demonstração) |
| `.vercelignore` | não enviava `migrations/` | envia, porque o Postgres é criado por elas |

## Como funciona

- Na primeira vez, cria as tabelas pelas migrations e cadastra as peças de exemplo.
- Nas outras, não apaga nem troca nada. Migrations novas são aplicadas sozinhas.
- Se vários servidores ligam juntos, uma trava faz um preparar o banco e os outros esperarem.
- Se `DEMO_ADMIN_PASSWORD` mudar na Vercel, a senha do painel muda junto.
- Pedidos novos começam no 1001, para não coincidir com os números do banco temporário.

## Como foi testado

- 141 testes em SQLite. Antes de acrescentar os 2 últimos, os outros 139 também passaram no Postgres da Neon, em uma área separada que foi apagada.
- Dois servidores ligando ao mesmo tempo, dados mantidos depois de religar e troca da senha.
- `flask db check` sem diferença entre as migrations e os modelos no Postgres.

## Como revisar

`git diff origin/back-19-data-de-entrega..origin/back-20-banco-da-demo`

## Riscos

- Os dados digitados na demonstração agora ficam guardados. **Testar só com nome, CPF e endereço inventados.**
- O estoque baixa de verdade. Se uma peça esgotar, aumente o estoque dela no painel.
- A promoção de exemplo termina em 14 dias e não volta sozinha. Dá para criar outra no painel.
- Fotos enviadas pelo painel continuam sumindo: ficam em arquivo, não no banco. Falta um armazenamento de fotos.
- O banco grátis dorme quando ninguém usa, e a primeira visita pode demorar um pouco mais.
- Para voltar atrás, desligue o banco do projeto na Vercel e publique de novo: o site volta ao SQLite temporário.
