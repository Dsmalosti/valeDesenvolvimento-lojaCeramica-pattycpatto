import os
import shutil
from datetime import datetime, timedelta, timezone  # [back-08-metricas-painel]

import click
from flask import current_app

from .extensions import db
from .models import Category, Order, OrderItem, OrderStatus, Product, ProductImage, Promotion, User  # [back-03-fotos-e-medidas] + ProductImage  [back-12-promocoes] + Promotion

from .utils.datas import hoje  # [back-12-promocoes]


def register_cli(app):
    @app.cli.command("create-admin")
    @click.argument("email")
    @click.argument("password")
    @click.option("--name", default="Administrador")
    def create_admin(email, password, name):
        """Cria um usuário administrador: flask create-admin email senha"""
        user = User.query.filter_by(email=email).first() or User(email=email, name=name)
        user.is_admin = True
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Admin {email} pronto.")

    # [back-22-superfrete] Novo comando: confere a conta da SuperFrete sem gastar nada. Não mostra o token nem dados da conta.
    @app.cli.command("conferir-superfrete")
    def conferir_superfrete():
        """Diz se o token, o CEP e o cálculo de frete da SuperFrete estão certos."""
        from .services.shipping_service import ShippingService
        linhas = ShippingService().conferir()
        for ok, texto in linhas:
            click.echo(("[ok]    " if ok else "[falta] ") + texto)
        if not all(ok for ok, _ in linhas):
            raise SystemExit(1)

    # [back-23-etiqueta-no-painel] Novo comando: rodar uma vez, com o site já no endereço definitivo.
    @app.cli.command("ligar-avisos-superfrete")
    def ligar_avisos_superfrete():
        """Pede à SuperFrete para avisar o site quando um pacote for postado ou entregue."""
        from .services.label_service import LabelError, LabelService
        if not app.config["BASE_URL"].startswith("https://"):
            raise click.ClickException("BASE_URL precisa ser o endereço do site, com https://.")
        try:
            segredo = LabelService().ligar_avisos()
        except LabelError as erro:
            raise click.ClickException(str(erro))
        click.echo("Avisos ligados. Guarde no servidor, sem mandar para ninguém:")
        click.echo("SUPERFRETE_WEBHOOK_SECRET=" + segredo)

    # [back-24-pagamento-real] Novo comando: confere a conta do Mercado Pago sem cobrar nada. Não mostra o token nem dados da conta.
    @app.cli.command("conferir-mercadopago")
    def conferir_mercadopago():
        """Diz se o token, o segredo dos avisos e o endereço do site estão certos."""
        from .services.payments import PaymentError
        from .services.payments.mercadopago_gateway import MercadoPagoGateway
        c = app.config
        linhas = [(c["PAYMENT_PROVIDER"] == "mercadopago", "PAYMENT_PROVIDER=mercadopago"),
                  (bool(c["MERCADOPAGO_ACCESS_TOKEN"]), "MERCADOPAGO_ACCESS_TOKEN preenchido"),
                  (bool(c["MERCADOPAGO_WEBHOOK_SECRET"]), "MERCADOPAGO_WEBHOOK_SECRET preenchido (sem ele, os avisos são recusados)"),
                  (c["BASE_URL"].startswith("https://"), "BASE_URL com https:// (sem isso, o Mercado Pago não avisa o site)")]
        if c["MERCADOPAGO_ACCESS_TOKEN"]:
            try:
                conta = MercadoPagoGateway(c).conta()
                teste = c["MERCADOPAGO_ACCESS_TOKEN"].startswith("TEST-") or "test_user" in (conta.get("tags") or [])
                linhas.append((True, "Conta " + ("de TESTE: nenhum dinheiro de verdade" if teste else "REAL: as compras cobram de verdade")))
                linhas.append((conta.get("site_id") == "MLB", "Conta do Brasil"))
            except PaymentError:
                linhas.append((False, "O Mercado Pago não aceitou o token"))
        for ok, texto in linhas:
            click.echo(("[ok]    " if ok else "[falta] ") + texto)
        if not all(ok for ok, _ in linhas):
            raise SystemExit(1)

    # [back-25-emails] Novo comando: confere a configuração. Só manda e-mail se você pedir com --para.
    @app.cli.command("conferir-email")
    @click.option("--para", help="Manda um e-mail de teste para este endereço.")
    def conferir_email(para):
        """Diz se o envio de e-mails está configurado: flask conferir-email --para voce@dominio"""
        from .services.email_service import EmailService
        c, servico = app.config, EmailService()
        linhas = [(c["EMAIL_PROVIDER"] == "resend", "EMAIL_PROVIDER=resend"),
                  (bool(c["RESEND_API_KEY"]), "RESEND_API_KEY preenchida"),
                  ("@" in c["EMAIL_REMETENTE"], "EMAIL_REMETENTE com um e-mail do domínio da loja"),
                  ("@" in c["LOJA_EMAIL"], "LOJA_EMAIL com o e-mail da Patricia"),
                  (c["BASE_URL"].startswith("https://"), "BASE_URL com https:// (os links dos e-mails usam ela)")]
        if para:
            linhas.append((servico.conta_criada(User(id=0, name="Teste", email=para)), "E-mail de teste aceito para envio"))
        for ok, texto in linhas:
            click.echo(("[ok]    " if ok else "[falta] ") + texto)
        if not all(ok for ok, _ in linhas):
            raise SystemExit(1)

    # [back-01-base-vitrine] Novo comando, só para a demonstração à cliente.
    # Cria as tabelas (se faltarem), as categorias, peças de exemplo com as fotos
    # de static/img/demo e alguns pedidos. Não roda em produção.
    @app.cli.command("seed-demo")
    @click.option("--admin-email", envvar="DEMO_ADMIN_EMAIL", required=True)
    @click.option("--admin-password", envvar="DEMO_ADMIN_PASSWORD", required=True)
    def seed_demo(admin_email, admin_password):
        """Popula o banco com dados de exemplo: flask seed-demo"""
        if os.getenv("FLASK_ENV", "development") == "production":
            raise click.ClickException("seed-demo só roda em desenvolvimento.")
        db.create_all()
        seed_demo_data(admin_email, admin_password)
        click.echo(f"Demo pronta: {Product.query.count()} peças, {Order.query.count()} pedidos.")


# nome, categoria, preço em centavos, estoque, foto (sem extensão), descrição
# Ordem: utilitários primeiro e biojoias por último, para as joias aparecerem
# como as peças mais novas na home (a loja lista das mais novas para as mais antigas).
PECAS_DEMO = [
    # Utilitários: fotos provisórias de banco de imagens até chegarem as fotos da Patricia
    ("Copo Rústico", "Utilitários", 7500, 8, "util-caneca",
     "Copo de 250 ml sem alça, para água, suco ou café. Pode ir à lava-louças."),
    ("Tigela Respingo Azul", "Utilitários", 11000, 6, "util-tigela",
     "Tigela de 15 cm com borda ondulada e esmalte azul respingado. Pé sem esmalte."),
    ("Prato Raso Borda Café", "Utilitários", 12000, 10, "util-prato",
     "Prato raso de 26 cm com borda em marrom café, para a mesa do dia a dia e para receber."),
    ("Vaso Salpicado", "Utilitários", 14000, 3, "util-vaso",
     "Vaso de 14 cm para um galho ou flores secas. Interior impermeabilizado."),
    ("Prato de Servir", "Utilitários", 22000, 2, "util-travessa",
     "Prato grande de 32 cm para servir à mesa: assados, saladas, frutas."),
    ("Cumbuca de Chá Rosé", "Utilitários", 6900, 7, "util-xicara",
     "Cumbuca de 150 ml sem alça, para chá ou café coado, com esmalte rosé por dentro."),
    ("Garrafa Verde-água", "Utilitários", 18000, 2, "util-jarra",
     "Garrafa de 700 ml para água ou flores, em esmalte verde-água."),
    ("Conjunto Mesa Posta", "Utilitários", 39000, 1, "util-conjunto",
     "Duas tigelas, um vaso e uma jarra que conversam entre si. Peças únicas, vendidas juntas."),
    # Biojoias: fotos reais das peças da Patricia (nomes e preços provisórios, a confirmar com ela)
    # (em ordem inversa à da vitrine: a última da lista aparece primeiro na loja)
    ("Conjunto Gota Café", "Biojoias", 16900, 2, "joia-conjunto-gota-cafe",
     "Pingente em gota no cordão de couro e um par de brincos no mesmo esmalte café, quase preto, com brilho."),
    ("Brinco Âmbar Riscado", "Biojoias", 7900, 5, "joia-ambar-riscado",
     "Par pequeno de argila clara com riscos em esmalte âmbar. Discreto, para o dia a dia."),
    ("Brinco Disco Areia", "Biojoias", 8500, 4, "joia-disco-areia",
     "Disco vazado com metade em argila crua cor de areia e metade em esmalte branco brilhante."),
    ("Pingente Folha Musgo", "Biojoias", 9900, 3, "joia-folha-musgo",
     "Folha comprida com as nervuras marcadas na argila e esmalte verde-musgo que escorre para o marrom nas bordas."),
    ("Brinco Disco Mata", "Biojoias", 8900, 3, "joia-disco-mata",
     "Disco vazado com esmalte verde e azul que se misturam na queima, sobre argila clara."),
    ("Conjunto Azul-Noite", "Biojoias", 16900, 2, "joia-conjunto-azul-noite",
     "Pingente e brincos em azul quase preto, com reflexo metálico que muda conforme a luz."),
    ("Brinco Disco Oliva", "Biojoias", 8900, 2, "joia-disco-oliva",
     "Disco de forma orgânica com faixas em verde-oliva e azul sobre a argila clara."),
    ("Colar Três Gotas", "Biojoias", 18900, 1, "joia-colar-tres-gotas",
     "Três gotas de cerâmica em esmalte dourado e café, presas num cordão preto ajustável."),
    ("Brinco Disco Mar", "Biojoias", 8900, 3, "joia-disco-mar",
     "Disco vazado em azul claro fosco e azul-escuro metálico, como a linha onde o mar escurece."),
    ("Brinco Folha Turquesa", "Biojoias", 8900, 4, "joia-folha-turquesa",
     "Par de folhas em esmalte turquesa craquelado: as rachaduras finas do vidrado aparecem na queima e nenhum par sai igual."),
    ("Brinco Disco Lagoa", "Biojoias", 8900, 2, "joia-disco-lagoa",
     "Disco vazado em três tons: argila clara, oliva e um azul que escorre até a borda."),
    ("Conjunto Pimenta", "Biojoias", 15900, 2, "joia-conjunto-pimenta",
     "Pingente e brincos em forma de pimenta, em vermelho brilhante. Leves, para usar com roupa clara."),
]

# [back-03-fotos-e-medidas] peso (g), altura, largura e comprimento (cm) da caixa, por categoria. Provisório.
MEDIDAS_DEMO = {"Biojoias": (80, 4, 11, 16), "Utilitários": (700, 12, 18, 22)}


def _foto_demo(stem: str) -> str | None:
    """Copia static/img/demo/<stem>.webp para a pasta de uploads e devolve o nome."""
    origem_dir = os.path.join(current_app.static_folder, "img", "demo")
    for ext in ("webp", "jpg", "jpeg", "png"):
        origem = os.path.join(origem_dir, f"{stem}.{ext}")
        if os.path.exists(origem):
            destino_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(destino_dir, exist_ok=True)
            nome = f"demo-{stem}.{ext}"
            shutil.copyfile(origem, os.path.join(destino_dir, nome))
            return nome
    return None


def seed_demo_data(admin_email: str, admin_password: str) -> None:
    from .services.product_service import slugify

    admin = User.query.filter_by(email=admin_email.lower()).first() or \
        User(email=admin_email.lower(), name="Patricia")
    admin.is_admin = True
    admin.set_password(admin_password)
    db.session.add(admin)

    categorias = {}
    for nome in ("Biojoias", "Utilitários"):
        cat = Category.query.filter_by(slug=slugify(nome)).first() or Category(name=nome, slug=slugify(nome))
        db.session.add(cat)
        categorias[nome] = cat
    db.session.flush()

    agora = datetime.now(timezone.utc)  # [back-08-metricas-painel]
    produtos = {}
    for ordem, (nome, cat, preco, estoque, foto, desc) in enumerate(PECAS_DEMO):  # [back-08] antes sem enumerate
        prod = Product.query.filter_by(slug=slugify(nome)).first() or Product(slug=slugify(nome))
        prod.name, prod.price_cents, prod.stock, prod.description = nome, preco, estoque, desc
        prod.category, prod.is_active = categorias[cat], True
        # [back-08-metricas-painel] peça de exemplo "à venda há 75 dias" (antes: criada agora), para existirem
        # peças paradas. Os minutos mantêm a ordem da vitrine (da mais nova para a mais antiga).
        if prod.id is None:
            prod.created_at = agora - timedelta(days=75) + timedelta(minutes=ordem)
        prod.image = _foto_demo(foto) or prod.image
        # [back-03-fotos-e-medidas] a foto também entra na galeria (antes só existia prod.image).
        if prod.image and not prod.images:
            prod.images.append(ProductImage(filename=prod.image, position=0))
        # [back-03-fotos-e-medidas] peso e medidas de exemplo, da peça embalada (a Patricia confirma).
        if prod.weight_g is None:
            prod.weight_g, prod.height_cm, prod.width_cm, prod.length_cm = MEDIDAS_DEMO[cat]
        db.session.add(prod)
        produtos[nome] = prod
    db.session.flush()

    # [back-12-promocoes] novo: uma promoção de exemplo no ar, para a aba Promoções não nascer vazia.
    if Promotion.query.count() == 0:
        nomes = ("Brinco Disco Lagoa", "Brinco Disco Oliva", "Pingente Folha Musgo", "Cumbuca de Chá Rosé")
        db.session.add(Promotion(name="Achados do ateliê", percent=15, starts_on=hoje() - timedelta(days=1),
                                 ends_on=hoje() + timedelta(days=14), products=[produtos[n] for n in nomes]))

    if Order.query.count() == 0:
        # [back-08-metricas-painel] antes eram 3 pedidos, todos de hoje. O último campo é "há quantos dias".
        exemplos = [
            ("Marina Alves", "marina@exemplo.com", "Rua das Acácias, 120, ap. 32\nPinheiros, São Paulo, SP\n05422-010",
             OrderStatus.PAID, [(produtos["Brinco Folha Turquesa"], 1), (produtos["Copo Rústico"], 2)], 0),
            ("Helena Souza", "helena@exemplo.com", "Av. Brasil, 845\nCentro, Campinas, SP\n13010-000",
             OrderStatus.PENDING, [(produtos["Brinco Disco Mar"], 1)], 1),
            ("Luiza Martins", "luiza@exemplo.com", "Rua Ouro Preto, 51\nSanto Agostinho, Belo Horizonte, MG\n30170-040",
             OrderStatus.SHIPPED, [(produtos["Prato Raso Borda Café"], 4), (produtos["Tigela Respingo Azul"], 4)], 3),
            ("Marina Alves", "marina@exemplo.com", "Rua das Acácias, 120, ap. 32\nPinheiros, São Paulo, SP\n05422-010",
             OrderStatus.DELIVERED, [(produtos["Brinco Folha Turquesa"], 2), (produtos["Conjunto Pimenta"], 1)], 33),
            ("Beatriz Nunes", "beatriz@exemplo.com", "Rua do Sol, 77\nBoa Vista, Curitiba, PR\n82540-000",
             OrderStatus.DELIVERED, [(produtos["Colar Três Gotas"], 1), (produtos["Brinco Folha Turquesa"], 1)], 40),
            ("Renata Dias", "renata@exemplo.com", "Rua das Flores, 9\nCentro, Santos, SP\n11010-000",
             OrderStatus.PENDING, [(produtos["Conjunto Azul-Noite"], 1)], 6),
        ]
        for nome, email, endereco, status, itens, dias in exemplos:
            pedido = Order(customer_name=nome, customer_email=email, shipping_address=endereco, status=status,
                           created_at=agora - timedelta(days=dias))
            total = 0
            for prod, qtd in itens:
                pedido.items.append(OrderItem(product=prod, product_name=prod.name,
                                              unit_price_cents=prod.price_cents, quantity=qtd))
                total += prod.price_cents * qtd
            pedido.total_cents = total
            db.session.add(pedido)
    db.session.commit()
