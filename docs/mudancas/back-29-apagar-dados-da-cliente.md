# back-29-apagar-dados-da-cliente

## O que mudou

A Patricia agora atende um pedido de exclusão de dados pelo painel. **Sem migration e sem dependência nova.**

| Onde | Antes | Agora |
|---|---|---|
| Menu do painel | sem clientes | "Clientes": quem tem conta ou já comprou, com busca |
| Página da cliente | não existia | pedidos dela e "Apagar os dados", com botão de segurar |
| Página do pedido | só os dados | link "Ver tudo desta cliente" |
| Privacidade | não dizia o que some na exclusão | diz o que é apagado e o que fica |

O trabalho fica em `app/services/customer_service.py`.

## Regras

- **Some:** a conta e, em cada pedido, nome, e-mail, CPF, celular, endereço, rastreio e número da etiqueta. Do pagamento sai o link e o que tiver dado pessoal.
- **Fica:** peças, valores, data e situação. A tela "Vendas" não muda.
- **Trava:** pedido pago ou enviado, pedido que ainda pode ser pago, ou aviso de pagamento aberto. Ou apaga tudo, ou nada.
- Pedido antigo sem pagar vira Cancelado, porque não há mais para quem cobrar.
- Pedido entregue há menos de 120 dias (90 da garantia, mais a entrega) mostra um aviso, mas não trava.
- Quem comprou sem conta é reconhecida pelo e-mail. Pedido com o mesmo e-mail, mas feito pela conta de outra pessoa, não é apagado: a tela avisa.
- A conta do painel nunca é apagada.

## Linhas do Diogo que mudaram

- `metrics_service.py`, `voltaram`: ignora pedidos com dados apagados, que pareceriam uma cliente só.
- `email_service.py`, `_enviar`: não tenta mandar sem endereço.
- `admin.js`, segurar para confirmar: se falta marcar algo obrigatório, avisa em vez de encher.

## Como foi testado

- 298 testes, 17 novos em `tests/test_apagar_dados.py`. Um deles procura os dados da cliente em todas as colunas depois de apagar.
- Smoke de todas as rotas, com as três novas: visitante e cliente são barrados.
- Navegador em 390 e 1440 px: busca, segurar sem marcar, toque curto e exclusão completa. Sem erro no console.
- **Não testado:** a exclusão no Postgres. Os testes usam SQLite, que ignora a trava contra dois cliques ao mesmo tempo.

## Como revisar

`git diff origin/back-28-paginas-legais..origin/back-29-apagar-dados-da-cliente`

## Riscos

- **Não tem volta.** Só uma cópia de segurança do banco traria os dados de novo.
- Alguém pode se passar pela cliente. O site pede que a Patricia confirme, mas quem confere é ela.
- O advogado precisa dizer se dá para apagar antes dos 5 anos (`docs/TEXTOS-LEGAIS.md`).
