# Segurança da loja

## Antes de publicar o site de verdade

1. `FLASK_ENV=production`. Sem ela, o site sobe no modo de desenvolvimento, sem as proteções.
2. `SECRET_KEY` própria, longa e aleatória. Com a chave de exemplo, o site se recusa a subir. Para gerar: `python -c "import secrets; print(secrets.token_hex(32))"`.
3. `PROXIES`: quantos intermediários existem entre a visita e o site. Sem ela, o site se recusa a subir. Veja abaixo.
4. Rodar de novo o scan completo do Claude Security (`/claude-security`). O primeiro foi em 24/12/2026: `docs/mudancas/back-30-correcoes-do-scan.md`.

## O que é a `PROXIES`

Publicado, o site fica atrás de um intermediário (o servidor da hospedagem, às vezes também a Cloudflare). Sem saber quantos são, todas as visitas parecem vir do mesmo endereço.

- **Vazia ou 0:** só no computador e na demonstração. No site de verdade, dá erro ao iniciar, porque os limites por endereço ficariam desligados.
- **1:** um intermediário, como na Vercel. A demonstração já usa.
- **2 ou mais:** por exemplo, Cloudflare na frente da hospedagem.

Confirme o número na documentação da hospedagem. Um número maior que o certo deixa a pessoa inventar o próprio endereço; um menor faz todo mundo dividir o mesmo limite.

## Limites

| Ação | Por conta | Por endereço |
|---|---|---|
| Senha errada | 8 em 15 minutos | 40 em 15 minutos |
| Esqueci minha senha | 3 por hora | 10 por hora |
| Criar conta | | 10 por hora |
| Fechar pedido | 3 sem pagar ao mesmo tempo (por CPF ou navegador, contados no banco) | 20 por hora, até 30 unidades |
| Calcular frete | | 60 em 10 minutos |
| Tentar pagar de novo | 10 em 10 minutos, por pedido | |
| Consultar o Mercado Pago | 1 a cada 20 segundos, por pedido | |

Cada pedido leva até 5 unidades de cada peça e 30 peças diferentes (`cart_service.py`).

Fora os 3 pedidos sem pagar, a contagem fica na memória do servidor. Tudo zera quando ele reinicia.

**Na Vercel o limite é fraco.** Ela liga vários servidores ao mesmo tempo e cada um conta sozinho: no teste de 23/12/2026, mais de 20 senhas erradas passaram antes de o bloqueio aparecer, e só em parte das tentativas. Num servidor único, o bloqueio vem na 9ª. Se a loja definitiva ficar na Vercel, ou em vários processos, é preciso guardar a contagem no banco (tabela nova, com migration).
