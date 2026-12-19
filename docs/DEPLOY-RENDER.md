# Publicar a demonstração no Render (grátis)

Serve para mostrar o site ao Diogo e à Patricia com um link fixo. **Não é a loja definitiva.**

## Passo a passo

1. Esperar o PR da `back-05-deploy-render` entrar na `main`.
2. Entrar em <https://dashboard.render.com> com uma conta do GitHub que tenha acesso a este repositório. Como ele é do Diogo, o mais simples é ele fazer.
3. **New > Blueprint**, escolher este repositório. O Render lê o `render.yaml` sozinho.
4. O Render pede dois valores: `DEMO_ADMIN_EMAIL` e `DEMO_ADMIN_PASSWORD` (o login do painel). Use uma senha forte, criada só para isso. A `SECRET_KEY` ele gera.
5. Conferir que o plano é **Free** e confirmar.
6. Quando terminar, abrir o endereço `.onrender.com` no celular.

## O que esperar do plano grátis

- Dorme depois de 15 minutos sem visita e leva cerca de 1 minuto para acordar. Abra o link antes de mostrar para a Patricia.
- Nada fica guardado: a cada reinício ou nova publicação, peças, fotos e pedidos voltam aos de exemplo. **Não cadastrar peça de verdade aqui.**
- Pagamento simulado e site fora do Google (sem faixa de aviso desde a back-11).

## Se der erro

- "Defina SECRET_KEY no ambiente": falta a variável `SECRET_KEY` no serviço.
- Login do painel não entra: conferir as duas variáveis `DEMO_ADMIN_*` e publicar de novo.

## Para a loja definitiva (outra branch)

Plano pago, Postgres com backup e disco para as fotos: cerca de US$ 13,25 por mês em 18/12/2026 (site 7, banco 6, disco de 1 GB 0,25). Faltam também pagamento real, frete e a revisão de segurança do roadmap.
