---
name: vale-fluxo-de-projeto
description: Use em todo projeto de cliente da Vale Tec (Adauto + Diogo) — da proposta ao site no ar: docs, design, front, integração com o backend do Diogo por branch e PR no GitHub, testes, segurança, deploy e entrega ao cliente.
---

# Fluxo de projeto da Vale Tec (do zero até o cliente final)

Este é o jeito que a Vale Tec trabalha, aprendido no Annymus (SaaS de academia). Vale para qualquer
projeto novo: site, loja, sistema. Siga as fases na ordem. Não pule fase porque "é simples".

## Quem é quem

- **Adauto**: dono do projeto, técnico de informática e dev júnior. Faz o design e o front com o Claude,
  implementa mudanças de backend quando combinado e faz a manutenção depois. Está aprendendo: explique
  o que está fazendo e por quê, nunca entregue só o código.
- **Diogo** (primo): dono do backend e do GitHub do projeto. Revisa cada branch e faz o merge.
  Nada vai pra `main` sem o OK dele. Geralmente é quem sobe o projeto em produção.
- **Cliente**: aprova design e conteúdo. Não é técnico: fale com ele por telas, prints e demo.

## Como falar com o Adauto

- Primeira frase: a verdade desconfortável ou a falha no raciocínio dele. Sem aquecimento, sem elogio.
- Marque a confiança: **[Certo]** evidência forte, **[Provável]** inferência sólida, **[Chutando]** lacuna.
- Discorde com estrutura: "Discordo porque X. Eu faria Y. O risco do seu jeito é Z." Não recue sem informação nova.
- Português do Brasil, tom de sócio técnico, direto. Termos difíceis: explique em uma linha.
- Pergunte antes de começar trabalho grande (decisões que só ele pode tomar). Uma pergunta por vez.

## Fase 1 — Entender o projeto (antes de qualquer tela)

1. Ler a proposta (normalmente um PDF do Diogo) e os documentos do cliente na pasta do projeto no Drive.
2. Escrever os docs base no projeto do claude.ai (`claude/<nome>.md`):
   - **PRD**: problema, público, o que o cliente quer vender ou resolver, telas, o que fica FORA do escopo.
   - **TRD**: stack, onde roda, integrações (pagamento, e-mail, WhatsApp), segurança, riscos.
   - **Esquema do banco**: tabelas e colunas. Nome do campo no formulário = nome da coluna no banco.
   - **Plano de implementação**: fases com critério de entrada e de saída.
3. Separar numa lista **"Decisões do cliente/Adauto"** tudo que não é código: preço, domínio, conta de
   pagamento (Mercado Pago no MEI), textos, fotos, política de troca, termos e LGPD.

## Fase 2 — Design (protótipo navegável)

- Telas de **celular e desktop**, tema **claro e escuro**. O celular é o uso principal.
- Montar as telas **na ordem em que o cliente mais vai usar**, para conferir a continuidade do design.
- Identidade visual: a do CLIENTE (logo, cores, fotos dela). Azul e amarelo são da Vale Tec, não do cliente.
- Protótipo = templates Jinja + `static/` + um servidor mock (`_dev/app.py` com dados de exemplo em
  `fixtures.py`). Publicar o mock na Vercel para o cliente abrir no celular dele.
- Regra de alteração: **só mexer no que foi pedido**. O resto fica como está, na mesma ideia de design.
- Pedidos por partes, específicos. Entregar o **arquivo inteiro** para substituir, nunca trecho solto.
- Não reenviar arquivos que o Adauto já tem; só o que foi pedido ou mudou.

## Fase 3 — Contrato front ↔ back (escrever ANTES de integrar)

Doc `claude/Integracao-Front-Back.md` com:
- nome de cada endpoint que o template chama em `url_for('blueprint.funcao')`;
- `name` de cada campo de formulário = coluna do banco; todos os formulários em POST com `csrf_token`;
- variáveis que todo template recebe (`context_processor`: usuário, dados da loja, `csrf_token`);
- categorias de mensagem flash: `success | error | warning | info`;
- o que o front só mostra e o que o backend precisa bloquear de verdade (permissão é no servidor).

## Fase 4 — Integração com o backend (GitHub do Diogo)

**Onde trabalhar:** Claude Code no PC do Adauto, aberto **dentro da pasta do repositório**
(`C:\Users\Adauto Netto\Documents\GitHub\<repo>`), nunca dentro do Google Drive (git + sincronização
do Drive corrompe arquivo). O front do Drive é só leitura: copiar de lá para o repo.

**Arquivos de controle na raiz do repo:**
- `CLAUDE.md`: as regras abaixo, lidas sozinhas em toda sessão.
- `docs/ROADMAP-LANCAMENTO.md`: tudo que falta até o cliente, na ordem de uso, mais a seção
  "Decisões do Adauto". É o que permite retomar de onde parou.
- `docs/Log-Branches.md`: tabela branch, sai de, o que tem, testes, estado.

**Regras de branch e PR:**
1. Uma tela ou um assunto por branch: `front-NN-<tela>` (só front) e `back-NN-<assunto>` (mexe no backend).
2. **Branches empilhadas:** cada uma sai da anterior. PRs na ordem (`front-01 -> main`,
   `back-01 -> front-01`, e assim por diante). Quando um PR entra, o próximo troca a base para `main`.
3. Só passa pra próxima com a atual **100%**: testes passando, doc escrito, commit e push feitos.
4. Toda branch `back-*` leva `docs/mudancas/<branch>.md`: o que mudou, por quê, como era antes,
   como foi testado, como revisar (`git diff origin/<anterior>..origin/<esta>`) e riscos.
5. Toda linha alterada no backend leva o comentário `# [<branch>] ...` dizendo o que era antes.
   Nada do código do Diogo é apagado sem combinar: a rota antiga continua até a nova entrar.
6. **Pare e pergunte ao Adauto antes de:** dependência nova ou removida, migration, mudança de modelo
   do banco, config de produção, segredo. Explique o que muda e o risco em português simples.
7. **Nunca:** push na `main`, `--force` em branch que já está no GitHub, commitar `.env`/senha/token,
   commitar `.pyc`/`__pycache__`.
8. Mensagem de commit em português, dizendo o quê e por quê. Ao fim de cada branch, resumo ao Adauto:
   branch, link do PR, o que mudou em 3 a 5 linhas, testes, o que precisa de decisão.

**Se o push falhar por permissão:** o Adauto precisa ser colaborador com escrita no repo do Diogo
(GitHub > Settings > Collaborators). Sessão na nuvem não dá push no repo do Diogo: o push é sempre
pelo Claude Code local ou pelo GitHub Desktop. Plano B: `git bundle` com as branches e o Adauto publica.

## Fase 5 — Testes (nada está pronto sem evidência)

- **Smoke de rotas:** test client do Flask, logado em cada perfil, GET em todas as rotas sem parâmetro.
  Resultado igual ou melhor que a `main`.
- **Fluxo da tela:** servidor de teste com banco SQLite descartável (nunca o banco real) + Playwright.
- Tamanhos: celular 360 e 390 px com toque, desktop 1440 px; temas claro e escuro; só teclado.
- Console sem erro e nenhum arquivo dando 404.
- **Antes e depois:** comparar HTML e posição dos popups com a versão anterior; só pode mudar o pedido.
- **iPhone:** o Safari só dispara clique em elemento "clicável". Fundo de popup e linha `<tr data-href>`
  precisam de `cursor:pointer` em `@media (hover:none)`. Teclado não encolhe `100dvh`: popup de baixo
  precisa acompanhar a `visualViewport`. Campos com fonte >= 16px (senão o iPhone dá zoom).
- Abrir os prints e olhar de verdade. Se não der pra testar algo (ex.: Safari real), dizer isso claramente.
- Rodar Python com `PYTHONDONTWRITEBYTECODE=1` quando o repo versiona `.pyc`.
- Guardar os scripts de teste fora do repo (pasta `harness`) e mandar ao Adauto junto.

## Fase 6 — Segurança (pré-condição de lançamento)

- CSRF em todo POST; validação sempre no servidor.
- Login: `session.clear()` antes do `login_user`; logout só por POST, com `session.clear()` ANTES do
  `logout_user()` (senão o "lembrar de mim" loga de volta); `?next=` só caminho do próprio site;
  e-mail comparado em minúsculo; rate limit no login (dependência nova: pedir OK).
- Cookies de produção: `Secure`, `HttpOnly`, `SameSite=Lax`.
- Isolamento: todo dado de cliente filtrado pela conta dona; id de outra conta devolve 404.
- Pagamento: webhook com assinatura conferida e idempotente; valor vem do provedor, não do formulário;
  guardar de onde veio a confirmação. Dinheiro em `Decimal`, nunca float.
- Segredos no `.env` fora do git. LGPD: coletar só o necessário, política de privacidade publicada.

## Fase 7 — Deploy

- Três ambientes quando o projeto crescer: desenvolvimento, homologação (o cliente testa) e produção.
- Padrão Vale Tec: **Render** (Web Service Starter + Postgres, mesma região, Virginia) para sistema com
  banco; **Vercel** para o mock e páginas estáticas. Grátis que "dorme" não serve para cliente pagando.
- Domínio do cliente apontado, HTTPS ativo, backup do banco ligado e testado.
- Antes de publicar: listar só os arquivos alterados, conferir que nada do Drive foi pisado.
- Depois de publicar: abrir o endereço real no celular, conferir os arquivos novos e o console.

## Fase 8 — Entrega ao cliente

- Apresentação: slides curtos (dor, solução tela a tela, próximos passos) + **demo ao vivo** com roteiro
  nas anotações. O cliente toca no celular; dados de exemplo avisados no começo.
- Lista do que só o cliente/Adauto decide e prazo de cada item.
- Treino do cliente por **vídeos e guias passo a passo** de cada tarefa (não treino presencial).
- Canal de suporte definido (quem responde e em que horário).

## Onde salvar cada coisa

- Docs do projeto: projeto do claude.ai, em `claude/<Nome>.md` (é o que as próximas conversas leem).
- Arquivos gerados: pasta do projeto no Drive, subpasta `Claude Outputs`. Front fonte: pasta do front no Drive.
- Código integrado: só no repositório do GitHub, por branch.
- Ao fechar uma etapa: atualizar o log de branches e o roadmap. É assim que a próxima sessão continua.

## Lições

- 17/12/2026: na loja da Patricia o site ficou quase só bege e marrom, fugindo das cores que ela pediu na proposta (verde-água, azul petróleo, caramelo), e o contato no computador ficou com letra enorme e rótulo minúsculo → antes de montar e antes de entregar cada tela, reler a seção de identidade visual da proposta e conferir no print se cada cor pedida aparece de verdade (fundos, botões, rodapé, painel), não só como token no CSS; olhar todo bloco também em 1440 px. (pedido: cores da proposta no site)
- 19/12/2026: pus a foto da Patricia num círculo grande que repetia a assinatura e não parecia do site → bloco novo reaproveita a estrutura que o site já tem (na Patty: cartão com faixa de esmaltes + foto retangular) e não repete o formato de outro bloco da mesma página. (pedido: foto em Nossa história)
