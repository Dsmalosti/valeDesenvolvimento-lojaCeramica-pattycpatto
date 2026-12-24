# back-22-superfrete

## O que mudou e por quê

A Patricia já envia pela SuperFrete. Este PR prepara a ligação da conta dela com a loja, sem gastar nada.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/services/shipping_service.py` | o envio à SuperFrete era montado dentro do cálculo | `_chamar()` faz o envio; o cálculo manda os mesmos dados |
| `app/services/shipping_service.py` | não existia | `conferir()`: testa token, CEP e um frete de exemplo |
| `app/cli.py` | não existia | comando `flask conferir-superfrete` |
| `docs/SUPERFRETE.md` | não existia | passo a passo, e o que falta para a etiqueta pelo painel |

Sem migration e sem dependência nova. Nenhuma tela mudou.

## Como foi testado

- 145 testes, com respostas no formato da documentação. Um deles confere que o comando não mostra token, nome nem CPF e só faz consultas.
- Smoke de rotas sem falhas.
- **Não testado com a SuperFrete de verdade:** falta o token da Patricia.

## Como revisar

`git diff origin/front-21-perguntas-frequentes..origin/back-22-superfrete`

## Riscos

- O comando mostra o saldo da conta. Rodar só em terminal da equipe.
- O formato real das respostas pode diferir da documentação. O comando avisa se isso acontecer.
