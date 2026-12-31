# Roadmap até o lançamento: Patty C Patto

Na ordem em que a cliente e as compradoras vão usar. Cada item vira uma branch (`front-NN-*` ou `back-NN-*`).

## Feito

- [x] back-01-base-vitrine: identidade, home, loja com filtro, produto, Nossa história, sacola, checkout visual, login/cadastro, painel (hoje, peças, pedidos, categorias), dados de demonstração.
- [x] front-02-ajustes-celular: ajustes achados nos prints para a Patricia (balão do slider, tabelas do painel no celular, preço com vírgula).

## Falta (precisa de OK do Adauto/Diogo por mexer no banco ou em dependência)

- [x] back-03-fotos-e-medidas: peça com até 8 fotos (capa escolhida no painel), peso e medidas da peça embalada; migrations do Flask-Migrate iniciadas.
- [x] front-04-cores-e-logo: cores da proposta aplicadas (antes o site era quase só bege e marrom), logo provisório recortado do Instagram, contato em cartões.
- [ ] Frete por CEP com SuperFrete (PAC e SEDEX) na sacola e no checkout.
- [ ] Mercado Pago real (cartão e Pix) com webhook conferido e idempotente.
- [x] E-mail de confirmação do pedido (back-25). Falta ligar o Resend com o domínio.
- [x] Área da cliente: meus pedidos, endereço, status e código de rastreio (back-26).
- [x] Código de rastreio no pedido, no painel (back-23).
- [x] Aviso à cliente com o rastreio (back-25).
- [x] Segurança: logout por POST, limite de tentativas, cookies de produção, `?next=` só do próprio site (back-26 e back-27).
- [x] Scan completo do Claude Security (24/12) e correções (back-30).
- [ ] Rodar o scan de novo antes do lançamento e definir `PROXIES` na hospedagem definitiva (`docs/SEGURANCA.md`).
- [ ] Contagem de tentativas no banco (migration), se a hospedagem usar vários servidores.
- [ ] Destaques da home escolhidos pela Patricia no painel (hoje: as peças mais novas).
- [x] Páginas de privacidade, termos e trocas em rascunho (back-28). Sem aviso de cookies: a loja só usa o essencial.
- [x] Apagar os dados de uma cliente pelo painel (back-29).
- [ ] Dados da Patricia e revisão de um advogado nos textos legais (`docs/TEXTOS-LEGAIS.md`).
- [x] back-05-deploy-render: receita da demonstração grátis no Render (`docs/DEPLOY-RENDER.md`); falta publicar.
- [x] back-06-demo-vercel: demonstração no ar em https://pattycpatto-demo.vercel.app (Render sem espaço; ver `docs/DEPLOY-VERCEL.md`).
- [x] front-07-ritmo-saindo-do-forno: troca de peças mais lenta e constante no celular.
- [x] back-08-metricas-painel: tela "Vendas" no painel (pacote 1, só com o que o banco já guarda).
- [x] front-09-loja-duas-colunas: duas peças por linha no celular.
- [x] back-10-categorias: editar e excluir categorias no painel; a loja mostra as categorias do banco.
- [x] back-11-demo-sem-aviso: demonstração sem a faixa de aviso, para mostrar à Patricia.
- [x] back-12-promocoes: a Patricia cria promoções no painel; a loja tem a página Promoções e mostra o preço com desconto.
- [x] front-13-menu-principal: menu Home, Loja, Promoções e Nossa história; o logo sobe ao topo na Home.
- [x] front-14-foto-patricia: na Nossa história, a foto grande e o avatar da assinatura passam a ser a foto da Patricia (antes: banco de imagens e plaquinha de esmalte). Na branch `claude/project-thread-te15jf`.
- [x] front-15-retrato-patricia: Nossa história abre no estilo da Home, com a foto da Patricia tratada e novo fundo; rosto dela na assinatura da Home. **Falta o OK da Patricia para o fundo montado.**
- [x] back-16-endereco-e-previa: endereço por campos com busca pelo CEP, e foto das peças no checkout. **O que falta está detalhado em `docs/PLANO-LANCAMENTO.md`.**
- [x] back-17-frete-e-dados-de-entrega: frete no pedido, CPF e celular. Falta só o token da SuperFrete e o CEP da Patricia para os valores reais.
- [x] back-18-compra-aprovada: animação de compra aprovada e espera automática do pagamento.
- [x] back-19-data-de-entrega: frete só no fechamento, com o dia previsto de chegada. Ficou em 3 dias úteis para postar.
- [x] back-20-banco-da-demo: banco fixo na demonstração; os pedidos não somem mais.
- [x] front-21-perguntas-frequentes: seção na Home, com link no rodapé e na página da peça. Textos definitivos na front-31.
- [x] back-22-superfrete: comando `flask conferir-superfrete` e o guia `docs/SUPERFRETE.md`. Falta a conta da Patricia.
- [x] back-23-etiqueta-no-painel: etiqueta e rastreio pelo painel (tem migration). Falta testar com a conta da Patricia.
- [x] back-24-pagamento-real: Mercado Pago conferindo valor, devolução e última peça. Falta testar com o token de teste (`docs/MERCADO-PAGO.md`).
- [x] front-31-textos-das-perguntas: as 18 perguntas definitivas, em grupos. Na branch `claude/project-thread-w8pa94`.
- [ ] Métricas, pacote 2 (precisa de campo novo no banco): lucro por peça, tempo até enviar, "avise-me quando voltar".
- [ ] Métricas, pacote 3 (precisa registrar visitas, LGPD): mais vistas, buscas sem resultado, origem da visita.
- [ ] Deploy definitivo (Render pago + Postgres + disco para as fotos), domínio, HTTPS, backup.

## Decisões do Adauto / da Patricia

- [ ] Logo em arquivo (o link do Gemini pede login).
- [ ] Horário de atendimento e cidade/estado do rodapé.
- [ ] Nomes, preços e estoque reais das peças; fotos dos utilitários.
- [ ] Etapas e prazos reais do "tempo de uma peça" (hoje: exemplo de 15 dias).
- [x] Perguntas e respostas das Perguntas frequentes (enviadas pelo Diogo em 31/12, na front-31).
- [ ] Conta Mercado Pago e conta SuperFrete da Patricia.
