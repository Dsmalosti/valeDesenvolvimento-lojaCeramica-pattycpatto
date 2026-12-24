# back-25-emails

## O que mudou e por quê

O site não enviava nenhum e-mail, e quem esquecia a senha perdia a conta. Agora existem cinco: conta criada, trocar a senha, pagamento confirmado, pacote a caminho e nova venda (para a Patricia). **Sem migration e sem dependência nova.**

| Arquivo | O que faz |
|---|---|
| `app/services/email_service.py` (novo) | monta e envia pelo Resend; assina o link da senha |
| `app/templates/emails/` (novos) | textos e visual |
| `app/services/order_service.py` | `_mudar` devolve a situação anterior; os e-mails saem quando o pedido anda para a frente |
| `app/services/label_service.py` | avisa quando a SuperFrete diz "postado" ou quando o código chega depois |
| `app/blueprints/auth/` | `/conta/esqueci` e `/conta/senha/<token>` |
| `app/blueprints/admin/routes.py` | botão para mandar de novo |
| `app/cli.py` | `flask conferir-email` |
| `config.py` | `EMAIL_PROVIDER`, `RESEND_API_KEY`, `EMAIL_REMETENTE`, `LOJA_EMAIL` |

## Cuidados

- E-mail que falha não derruba a venda. O envio espera no máximo 5 segundos.
- Aviso repetido não repete e-mail: ele só sai na mudança de situação, e o Resend descarta chave repetida por 24 horas.
- O link da senha vale 1 hora e uma vez só. Ele usa a `BASE_URL`, nunca o endereço da visita.
- A tela responde igual com ou sem conta.
- O e-mail da Patricia não leva CPF nem endereço. Só o primeiro nome da pessoa entra nos textos, e só se tiver apenas letras.
- A demonstração não envia nada.

## Como foi testado

- 217 testes, 23 novos em `tests/test_emails.py`, com um Resend de mentira.
- Navegador em 390 e 1440 px: criar conta, trocar a senha, comprar, enviar e abrir os cinco e-mails. Console limpo.
- Smoke de rotas sem falhas.
- **Não testado:** envio real pelo Resend, e a aparência dentro do Gmail e do Outlook. Falta o domínio.

## Como revisar

`git diff origin/back-24-pagamento-real..origin/back-25-emails`

## Riscos

- Trocar a senha não derruba quem já estava conectado em outro aparelho. Entra na back-27.
- Não há limite de tentativas no cadastro: alguém pode criar contas com o e-mail dos outros e gerar mensagens. Entra na back-27.
- A resposta de "Esqueci minha senha" demora um pouco mais quando a conta existe. O cadastro já conta que um e-mail existe, então o risco não aumenta. Rever os dois na back-27.
- O Resend passa a receber nome, e-mail e endereço da compradora. Isso precisa entrar na política de privacidade.
