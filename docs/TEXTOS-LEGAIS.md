# Textos legais da loja

Privacidade, termos e trocas foram escritos por IA, a partir do que o código faz. **São rascunhos: um advogado precisa revisar antes de valerem.** Enquanto `LOJA_TEXTOS_APROVADOS` estiver vazia, as páginas mostram "Rascunho".

Os textos ficam em `app/templates/legal/`.

## Dados que faltam

Vão no servidor, nunca no código, porque o repositório é público.

| Variável | O que é |
|---|---|
| `LOJA_NOME_LEGAL` | Nome completo da Patricia, ou da empresa |
| `LOJA_DOCUMENTO` | CPF ou CNPJ |
| `LOJA_ENDERECO` | Endereço completo |
| `LOJA_EMAIL_PUBLICO` | E-mail que as clientes veem |
| `LOJA_HOSPEDAGEM` | Empresa e país onde o site fica |
| `LOJA_TEXTOS_APROVADOS` | Dia da aprovação, por último |

O Decreto 7.962/2013 (art. 2º) manda mostrar nome, CPF ou CNPJ e endereço. Quem vende como pessoa física mostra o próprio CPF e o próprio endereço para todo mundo. Vale conversar com um contador sobre MEI ou CNPJ e sobre um endereço comercial.

## Perguntas para a Patricia

1. O envio de volta é por conta da loja quando a cliente desiste. Tudo bem? O texto diz que sim, porque o Decreto (art. 5º) fala em desistir sem ônus.
2. Quer aceitar troca sem defeito depois dos 7 dias?
3. Qual peça pode ir à lava-louças, ao micro-ondas e ter contato com comida? E o que as biojoias têm de metal (níquel dá alergia)? O Decreto manda avisar sobre riscos.

## Perguntas para o advogado

1. A desistência é pedida por um botão no site que abre o WhatsApp. O Decreto (art. 5º, § 1º) pede que possa ser "pela mesma ferramenta" da compra. Basta?
2. Peça feita sob encomenda também tem os 7 dias? O texto não faz exceção.
3. Pedidos ficam guardados por 5 anos (CDC, art. 27). Está certo também para os que nunca foram pagos? E se a cliente pedir a exclusão antes disso, a loja pode apagar nome, CPF e endereço, como o painel faz, ou precisa guardar por causa da garantia ou do imposto?
4. O Resend guarda e-mails nos Estados Unidos. O texto de transferência para fora do país basta?
5. Precisa indicar um encarregado de dados, ou basta o canal de contato (Resolução CD/ANPD 2/2022)?

## Quando uma cliente pede para apagar os dados

No painel: Clientes > nome dela > Apagar os dados (`back-29`). Antes, confirme que quem pediu é ela, pelo e-mail ou celular que ela usou na loja. Some a conta e, nos pedidos, nome, e-mail, CPF, celular, endereço e rastreio. Ficam peças, valores, data e situação. Conversas do WhatsApp, e-mails, SuperFrete e Mercado Pago são apagados em cada lugar. Cópias de segurança do banco guardam os dados até vencerem.

## O que o site ainda não faz sozinho

- **Apagar pedidos com mais de 5 anos.** O primeiro caso só aparece em 2031.
- **Lembrar qual versão a cliente aceitou.** Guarde um PDF de cada versão aprovada (imprimir a página já sai limpo).

## Quando mudar o texto

Se o site passar a coletar outro dado, usar outro serviço ou outro cookie: ajuste a página, some 1 na `versao` dela, atualize `LOJA_TEXTOS_APROVADOS` e guarde o PDF. Google Analytics ou Pixel do Instagram exigem também um aviso de cookies com aceitar e recusar. Um teste falha se aparecer cookie novo.

## Checklist jurídico (24/12/2026)

| Item | Situação | Onde |
|---|---|---|
| 1. Privacidade | ⚠️ rascunho | `/privacidade` |
| 2. Termos | ⚠️ rascunho | `/termos` |
| 3. Política de cookies | ⚠️ rascunho | `/privacidade#cookies` |
| 4. Aviso de cookies | ✅ não precisa: só cookie essencial | teste em `tests/test_paginas_legais.py` |
| 5. Reembolso | ⚠️ rascunho | `/trocas` |
| 6. Aviso nos formulários | ✅ | cadastro e fechamento |
| 7. Só os dados necessários | ✅ CPF e celular são para o envio | `checkout.html` |
| 8. Rastreamento | ✅ não há | |
| 9. Conteúdo de terceiros | ✅ não há; o ViaCEP recebe só o CEP | `main.js` |
| 10 a 14. Acessibilidade | ✅ no que esta branch mexe: títulos, `alt`, contraste e tamanho do toque. Falta a auditoria do site todo | |
| 15. Avaliação falsa | ✅ não há | |
| 16. Dados da empresa | ❌ faltam nome, CPF ou CNPJ e endereço | rodapé |
| 17. Direito das imagens | ✅ licenças em `CREDITOS.md`. A foto da Patricia tem fundo montado: trocar quando houver a real | |
| 18. Leis locais | ⚠️ depende dos itens acima | |
| 19. Outros riscos | ⚠️ faltam os avisos de uso e alergia | página da peça |

## Fontes

- [Decreto 7.962/2013, comércio eletrônico](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2013/decreto/d7962.htm)
- [Código de Defesa do Consumidor](https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm), arts. 18, 26, 27, 49 e 101
- [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm), arts. 9º, 16, 18 e 19
- [Guia de cookies da ANPD](https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia_orientativo_cookies_e_protecao_de_dados_pessoais)
- [Resend: onde os dados ficam](https://resend.com/security/gdpr)
