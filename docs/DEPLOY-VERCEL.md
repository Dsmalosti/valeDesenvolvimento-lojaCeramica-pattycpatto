# Demonstração na Vercel (só para teste)

Endereço: <https://pattycpatto-demo.vercel.app>
Conta: `valetec26-7725`, projeto `pattycpatto-demo`. Entrou no lugar do Render, que estava sem espaço.

Mande sempre esse endereço curto, que é público. O endereço comprido que a Vercel mostra a cada publicação
(`pattycpatto-demo-xxxx-valetec26-7725.vercel.app`) pede login da Vercel.

## Publicar uma versão nova

O projeto **não** está ligado ao GitHub: nada é publicado sozinho quando um PR entra na `main`.
Na pasta do projeto, rode um comando por vez:

```powershell
npx.cmd --yes vercel@69.5.0 link --project pattycpatto-demo
```

```powershell
npx.cmd --yes vercel@69.5.0 deploy --prod
```

Se o `link` perguntar se quer conectar o repositório do GitHub, responda que não.
O `link` cria a pasta `.vercel` e o arquivo `.env.local`: nunca commitar nenhum dos dois.

## Abrir o painel

O painel começa trancado. Na Vercel, em **Settings > Environment Variables** (ambiente Production), crie
`DEMO_ADMIN_EMAIL` e `DEMO_ADMIN_PASSWORD` com uma senha forte, só para isso, e publique de novo.

## Limites

- A Vercel liga cópias do site conforme o acesso, e cada cópia tem o próprio banco temporário. No teste, duas
  compras receberam o mesmo número de pedido. Um pedido, peça ou foto nova pode sumir ou dar "não encontrado".
- **Não cadastrar peça de verdade aqui.** A loja definitiva precisa de Postgres e de um lugar fixo para as fotos.
- Pagamento simulado e site fora do Google. A faixa de aviso saiu: avise quem receber o link que a compra não é de verdade.

## Tirar do ar

Na Vercel, abrir o projeto `pattycpatto-demo` > Settings > Delete Project.
