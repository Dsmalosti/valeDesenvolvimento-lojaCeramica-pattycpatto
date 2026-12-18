# Log de branches

| Branch | Sai de | O que tem | Testes | Estado |
|---|---|---|---|---|
| back-01-base-vitrine | main | Identidade visual, vitrine, painel, `flask seed-demo`, mensagens em português, fotos do Diogo, contato da home com rótulos | 12 passando; smoke 54/54 rotas | PR #1 aprovado e na `main` (17/12) |
| front-02-ajustes-celular | main | Balão do slider dentro da tela com "reduzir movimento"; pedidos e peças em cartões no celular; preço com vírgula na ficha da peça | 12 passando; smoke sem falhas; 390 px com e sem animação | PR #2 aprovado e na `main` (17/12) |
| back-03-fotos-e-medidas | main | Até 8 fotos por peça com capa escolhida no painel; peso e medidas da peça embalada; migrations iniciadas (`migrations/`) | 25 passando; smoke sem falhas; migration testada numa cópia do banco (subir e voltar); 390 px e 1440 px | PR #3 aprovado e na `main` (17/12) |
| front-04-cores-e-logo | main | Cores da proposta (verde-água, azul petróleo e caramelo) no site e no painel; logo do Instagram no topo, no contato e no painel; bloco "Fale com a Patricia" refeito em cartões | 25 passando; smoke sem falhas; 390 px e 1440 px | PR #4 aprovado e na `main` (18/12) |
| back-05-deploy-render | main | Demonstração grátis no Render: ambiente `demo`, `render.yaml`, gunicorn, faixa de aviso; logo redondo no celular | 29 passando; smoke sem falhas; início do zero numa cópia limpa; 360, 390 e 1440 px. Gunicorn e Render não testados | PR #5 aprovado e na `main` (18/12) |
| back-06-demo-vercel | main | Demonstração publicada na Vercel (`index.py`, `vercel.json`, `.vercelignore`); banco e fotos da demo na pasta temporária | 31 passando; smoke sem falhas; compra inteira testada no endereço publicado, 390 e 1440 px | PR #6 aprovado e na `main` (18/12) |
| front-07-ritmo-saindo-do-forno | main | No celular, "Saindo do forno" troca de peça mais devagar: cada uma fica cerca de 184 px de rolagem (antes 32 a 120, irregular) e a foto troca em 0,7 s | 31 passando; smoke sem falhas; rolagem medida em 360 e 390 px, descendo e subindo; 1440 px sem mudança | PR aberto para a `main` |
