# back-11-demo-sem-aviso

Pedido do Adauto: a Patricia precisa ver o site limpo, como vai ficar.

- **Antes:** na demonstração, uma faixa no topo dizia "Site de demonstração: os pedidos e pagamentos não são reais".
- **Agora:** sem faixa. O rodapé diz "Algumas fotos: Unsplash" em vez de "Fotos de demonstração".
- **Continua igual:** site fora do Google, pagamento simulado (a página de pagamento diz isso) e banco temporário.

Arquivos: `base.html`, `style.css`, `tests/test_demo.py` e os docs de deploy. Nada muda em produção.

**Testes:** `pytest` com 60 passando; smoke sem falhas.

**Como revisar:** `git diff origin/back-10-categorias..origin/back-11-demo-sem-aviso`

**Risco:** quem abrir o link sem saber pode achar que a compra é real e deixar nome e endereço. Mandar o link só para
quem está avaliando o site, e trocar pela loja definitiva antes de divulgar.
