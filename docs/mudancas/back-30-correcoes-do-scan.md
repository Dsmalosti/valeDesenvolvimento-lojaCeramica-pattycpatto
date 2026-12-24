# back-30-correcoes-do-scan

O Claude Security leu o projeto inteiro em 24/12/2026 e achou 9 falhas: nenhuma crítica ou alta, 1 média e 8 baixas. Esta branch corrige 7. **Sem migration e sem dependência nova.** Um commit por correção.

## O que mudou

| Falha | Antes | Agora |
|---|---|---|
| F1 (média): segurar o estoque sem pagar | 99 unidades de cada peça e pedidos sem fim | 5 de cada peça; 3 pedidos sem pagar por CPF ou navegador; 30 unidades por hora por endereço |
| F4: gastar a cota da SuperFrete | o fechamento com erro consultava sem limite | conta no mesmo limite de `/checkout/frete` |
| F5 e F7: limites desligados | sem `PROXIES`, sumiam sem avisar | o site de verdade não sobe sem ela |
| F6: gastar a cota do Mercado Pago | o intervalo ficava no cookie | conta no servidor; "tentar pagar de novo" vale 10 vezes em 10 minutos |
| F8: cópia escondida no e-mail | o link aceitava `?bcc=` | o endereço vai codificado (filtro `mailto`) |
| F9: sacola com peças inventadas | uma consulta ao banco por número | só peça à venda, até 30 diferentes, uma consulta para todas |

## O que ficou de fora

- **F2, senha por vários endereços:** precisa de contagem no banco (migration). Decidir junto com a hospedagem.
- **F3, "E-mail já cadastrado":** resolver exige confirmar o e-mail no cadastro, o que atrapalha quem quer comprar. Fica como está.

## Linhas que mudaram de comportamento

- `CartService.add` devolve `False` (peça fora da loja, vira 404) ou um aviso. Antes não devolvia nada.
- `CartService.update` só mexe no que já está na sacola.
- `OrderService.create_from_cart` pode levantar `MuitosPedidosError`.
- `tentar(...)` ganhou `quantas=`, para contar unidades.
- Termos de uso (rascunho): nova linha com o máximo de 5 unidades.

## Como foi testado

- 313 testes, 15 novos em `tests/test_scan.py`. Antes das correções, 14 deles falhavam; o outro garante que quem já pagou continua comprando.
- Quatro testes antigos foram ajustados: um usava o próprio atalho do cookie, um fazia 21 pedidos com o mesmo CPF e dois sobem o site de verdade, que agora pede `PROXIES`.
- Smoke de todas as rotas sem falhas. Peça, sacola e termos em 390 e 1440 px, sem erro no console.
- **Não testado:** Postgres e as contas reais da SuperFrete e do Mercado Pago.

## Como revisar

`git diff origin/main..origin/back-30-correcoes-do-scan`, ou commit por commit.

## Riscos

- **Publicação:** sem `PROXIES`, `FLASK_ENV=production` dá erro ao iniciar, inclusive em `flask db upgrade`. É de propósito.
- O F1 ficou bem mais difícil, mas não impossível: quem usar muitos endereços e CPFs inventados ainda consegue segurar peças. Os limites por endereço ficam na memória do servidor e são fracos na Vercel. O de 3 pedidos é contado no banco e vale em qualquer lugar.
- Clientes na mesma rede dividem as 30 unidades por hora.
