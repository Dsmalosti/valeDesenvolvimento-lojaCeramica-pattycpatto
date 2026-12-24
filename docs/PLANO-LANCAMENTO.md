# Plano do lançamento: entrega, recebimento, domínio e e-mails

Pesquisa de 19/12/2026. Preços mudam: confira na conta antes de fechar com a cliente.

## 1. Entrega

Como fica no dia a dia, dentro da proposta:

1. A compradora digita o CEP, escolhe PAC ou SEDEX e paga peças e frete juntos.
2. A Patricia recebe o aviso da venda e vê no painel tudo o que precisa copiar.
3. Ela gera a etiqueta no site ou aplicativo da SuperFrete e paga por lá (Pix, cartão ou saldo).
4. Imprime a etiqueta e a declaração de conteúdo (DACE), cola na caixa e leva a um ponto de postagem.
5. Cola o código de rastreio no painel. O site avisa a compradora por e-mail.

- A proposta deixa a **etiqueta emitida direto do painel** fora desta etapa. Foi feita na back-23, com o OK do Adauto; falta combinar se é cortesia ou cobrada à parte.
- **Falta pedir o CPF da compradora.** Ele é obrigatório na declaração de conteúdo dos envios pelos Correios. Vamos pedir também o telefone. Os dois precisam de coluna nova no banco.
- Sem nota fiscal, o envio leva a declaração de conteúdo eletrônica (DC-e), que a SuperFrete emite junto com a etiqueta. Se a Patricia precisa emitir nota, quem responde é um contador.
- Toda peça precisa de peso e medidas da caixa no cadastro.

## 2. Recebimento

- Conta Mercado Pago **no nome da Patricia**. O dinheiro vai direto para ela e não passa pela Vale.
- Taxas informadas no site do Mercado Pago: Pix 0,99%. Cartão à vista, 4,98% para receber na hora e 4,48% em 14 dias; em 30 dias é menor. Ela escolhe o prazo na conta.
- O valor do frete cai junto com o da peça, e dele ela paga a etiqueta.
- O código do Mercado Pago já existe (Diogo), mas nunca rodou de verdade. Antes de ligar:
  - somar o frete à cobrança;
  - conferir se o valor pago é o do pedido;
  - tratar devolução (hoje o pedido continua "pago") e venda da última peça para duas pessoas;
  - proteger `/checkout/pedido/<número>`: hoje quem troca o número vê o primeiro nome e o total de outro pedido.

## 3. Domínio e hospedagem

Os dois ficaram fora do valor do projeto, "a definir próximo ao lançamento".

- **Domínio:** no CPF da Patricia e pago por ela (R$ 40 por ano no Registro.br). A Vale entra como contato técnico e cuida da configuração. Trocar o titular depois exige formulário assinado.
- **Hospedagem (Render):** cerca de US$ 13 por mês (site US$ 7 + banco US$ 6), mais US$ 0,25 por GB de fotos. Falta decidir em qual conta fica.
- A demonstração na Vercel não serve para vender: o banco dela é temporário.

## 4. E-mails

Prontos na back-25, mas só saem de verdade com o domínio e o Resend ligados:

| Quando | Para quem | Na proposta? |
|---|---|---|
| Pagamento confirmado, com peças e endereço | compradora | sim |
| Pedido enviado, com link de rastreio | compradora | o código na área da cliente, sim; o e-mail é extra |
| Conta criada | compradora | extra |
| Esqueci a senha | compradora | extra, mas necessário |
| Nova venda | Patricia | extra, mas necessário |

- Serviço sugerido: Resend, grátis até 3.000 e-mails por mês e 100 por dia. Funciona sem biblioteca nova.
- Precisa do domínio próprio. Sem ele, os e-mails tendem a cair no spam.

## Ordem das branches

1. `back-17-frete-e-dados-de-entrega`: CPF, telefone, frete no pedido e cálculo da SuperFrete (**migration**). **Feito**; falta o token e o CEP da Patricia.
2. `back-18-compra-aprovada`: tela e animação de compra aprovada. **Feito.**
3. `back-19-data-de-entrega`: frete só no fechamento, com o dia de chegada. **Feito**, com 3 dias úteis para postar (decisão do Adauto).
4. `back-20-banco-da-demo`: banco fixo na demonstração da Vercel. **Feito.**
5. `front-21-perguntas-frequentes`: seção na Home, com textos provisórios até a Patricia mandar os dela. **Feito.**
6. `back-22-superfrete`: comando que confere a conta da SuperFrete. **Feito.**
7. `back-23-etiqueta-no-painel`: etiqueta e rastreio pelo painel (tem **migration**; fora da proposta). **Feito**, falta a conta da Patricia.
8. `back-24-pagamento-real`: Mercado Pago e as correções acima. **Feito**; falta testar com o token (`docs/MERCADO-PAGO.md`).
9. `back-25-emails`: os cinco e-mails e a troca de senha. **Feito**; falta o domínio e a conta no Resend (`docs/EMAILS.md`).
10. `back-26-area-da-cliente`: meus pedidos, com o rastreio. **Feito.**
11. `back-27-seguranca`: login, sair, limites e cabeçalhos. **Feito** (`docs/SEGURANCA.md`). 
12. `back-28-paginas-legais`: privacidade, termos e trocas. **Feito em rascunho**; faltam os dados da Patricia e o advogado (`docs/TEXTOS-LEGAIS.md`).
13. `back-29-apagar-dados-da-cliente`: lista de clientes e exclusão de dados no painel. **Feito.**
14. `back-30-correcoes-do-scan`: correções do Claude Security. **Feito.**
15. Publicação definitiva com domínio e uma compra real de teste.

## O que pedir à Patricia

- Conta no Mercado Pago e na SuperFrete, criadas por ela. Nunca pedir a senha.
- CEP de onde os pacotes saem.
- Peso e medidas da caixa de cada peça.
- Escolha do domínio.
- Se vende como pessoa física, MEI ou empresa.
- Prazo para embalar e regra de troca.

## Fontes

- [SuperFrete: emitir a DC-e](https://ajuda.superfrete.com/artigo/passo-a-passo-para-emitir-dc-e-com-a-superfrete/) e [documentação da API](https://superfrete.readme.io/reference/primeiros-passos)
- [Mercado Pago: checkouts e taxas](https://www.mercadopago.com.br/ferramentas-para-vender/check-out)
- [Registro.br: registrar domínio](https://registro.br/ajuda/tutoriais-administrativos/registrando-dominio/) e [trocar o titular](https://registro.br/ajuda/procedimentos-administrativos/alteracao-da-conta/)
- [Render: preços](https://render.com/pricing.md)
- [Resend: preços](https://resend.com/pricing.md)