# back-16-endereco-e-previa

## O que mudou e por quê

O endereço era uma caixa de texto só: a compradora podia esquecer o número ou o CEP, e o erro só aparecia na hora de enviar.

| Arquivo | Como era | Como ficou |
|---|---|---|
| `app/blueprints/checkout/forms.py` | campo `address` | `cep`, `street`, `number`, `complement`, `district`, `city`, `state`, e a propriedade `endereco`, que junta tudo |
| `app/blueprints/checkout/routes.py` | enviava `form.address.data` | envia `form.endereco` |
| `checkout/checkout.html` | caixa de texto; peças só com nome e preço | campos separados; peças com foto, e a linha abre a peça na loja |
| `_form_macros.html` | | campo com erro ganha `aria-invalid` e borda vermelha (vale para todos os formulários) |
| `main.js` | | o CEP preenche rua, bairro, cidade e estado; o CEP digitado no frete da sacola vai junto |

**Sem migration e sem dependência nova.** `Order.shipping_address` continua sendo um texto. Só muda o formato, uma parte por linha, pronto para a etiqueta.

## Serviço externo

O navegador consulta o ViaCEP (`viacep.com.br`), gratuito e sem cadastro. Só o CEP é enviado. Se o serviço falhar, aparece um aviso e a pessoa digita normalmente. O servidor valida tudo sem depender dele.

## Como foi testado

- 102 testes (`tests/test_endereco.py` é novo) e smoke de rotas sem falhas.
- Navegador em 320, 390, 820 e 1440 px, com CSRF: CEP real, CEP inexistente, ViaCEP fora do ar, falta do número, abrir a peça e voltar sem perder o que foi digitado, compra até o pagamento simulado.

## Como revisar

`git diff origin/front-15-retrato-patricia..origin/back-16-endereco-e-previa`

## Riscos

- Quem enviar o campo antigo `address` para `/checkout/` recebe erro de validação. No projeto, só os testes faziam isso, e foram atualizados.
- O total ainda não soma o frete. Isso entra na branch da SuperFrete.