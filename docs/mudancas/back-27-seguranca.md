# back-27-seguranca

## O mais importante: quantidade negativa na sacola

A sacola aceitava quantidade negativa. Com uma peça de R$ 200,00 e outra de R$ 90,00 com quantidade -2, o pedido saiu por R$ 51,18, frete incluído. Bastava alterar o formulário no navegador. O valor cobrado no pagamento sai desse total.

Agora a sacola só aceita de 1 a 99, ignora números negativos de sacolas antigas, e `OrderService.conferir_estoque` recusa o pedido se algum passar. Texto na quantidade dava erro 500 e agora vira 1.

## O resto

**Sem migration e sem dependência nova.**

| O que | Antes | Onde |
|---|---|---|
| Sair da conta | link que outro site podia abrir escondido | botão com proteção; limpa a sessão inteira |
| Trocar a senha | os outros aparelhos continuavam dentro | todos saem (`User.get_id`) |
| Senha errada, cadastro, pedido, frete | sem limite | `app/utils/limites.py` |
| Login com e-mail sem conta | respondia mais rápido e revelava quem é cliente | gasta o mesmo tempo |
| Chave pública no site de verdade | só a demonstração conferia | o site não sobe |
| Cabeçalhos | nenhum | `app/protecao.py`: só roda script do site, não abre dentro de outro site, https obrigatório |
| Trocar a senha com https | a proteção do formulário recusaria o envio (erro da back-25) | `Referrer-Policy: same-origin` |
| Formulário aberto por mais de 1 hora | erro em inglês, e a pessoa perdia o que digitou | vale enquanto a sessão durar; aviso em português |
| Painel | cópia na memória do navegador | `no-store` |

## Como foi testado

- 267 testes, 30 novos em `tests/test_seguranca.py`. Cada um repete o ataque ou o descuido.
- Dois testes antigos mudaram: o que esperava `no-referrer` e o que criava o site de verdade sem chave.
- Navegador em 390 e 1440 px: compra, conta, painel, prévia de foto, animação da compra, bloqueio por senha errada e sair. Nenhum erro no console, então a regra de scripts não travou nada.
- As bibliotecas do `requirements.txt` foram consultadas na base OSV: nenhuma falha conhecida em 23/12/2026.
- O `.env` nunca entrou no git.
- **Não testado:** Mercado Pago e SuperFrete reais com os cabeçalhos novos.

## Como revisar

`git diff origin/main...origin/back-27-seguranca`

Comece por `app/services/cart_service.py` e `app/services/order_service.py`.

## Riscos

- **Todo mundo precisa entrar de novo uma vez**, porque o formato da sessão mudou.
- **O site de verdade não sobe sem `SECRET_KEY` própria.** É de propósito.
- Sair da conta também esvazia a sacola.
- O limite fica na memória e não segura um ataque grande. **Na demonstração (Vercel) ele é fraco**, porque há vários servidores e cada um conta sozinho. Falta definir `PROXIES` na hospedagem definitiva (`docs/SEGURANCA.md`).
- O cadastro ainda diz "E-mail já cadastrado". Esconder isso exigiria confirmar o e-mail; o limite por endereço reduz o abuso.
- Script escrito direto na página precisa de `nonce` (`docs/TEMPLATES.md`).
- Esta revisão foi manual. O scan completo do Claude Security continua pendente.
