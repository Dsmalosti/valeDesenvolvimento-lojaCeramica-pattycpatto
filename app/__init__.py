import os

from flask import Flask, abort, send_from_directory  # [back-06-demo-vercel] + send_from_directory  [back-20-banco-da-demo] + abort

from config import config_by_name
from .extensions import db, migrate, login_manager, csrf
from .protecao import proteger  # [back-27-seguranca]


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    # [back-05-deploy-render] novo: só na demonstração publicada.
    # A chave padrão está no repositório público: com ela, qualquer um forjaria o login do painel.
    # [back-27-seguranca] antes só a demonstração conferia. O site de verdade subia com a chave pública, sem avisar.
    if app.config.get("SESSION_COOKIE_SECURE") and app.config["SECRET_KEY"] in ("", "dev-inseguro", "troque-esta-chave"):
        raise RuntimeError("Defina SECRET_KEY no ambiente para publicar o site.")
    # [back-30-correcoes-do-scan] novo: sem PROXIES, os limites por endereço se desligavam sem avisar, e qualquer um podia
    # bloquear a entrada de outra pessoa errando a senha dela. A demonstração continua podendo subir sem.
    if app.config.get("SESSION_COOKIE_SECURE") and not app.config.get("DEMO") and app.config["PROXIES"] < 1:
        raise RuntimeError("Defina PROXIES no ambiente para publicar o site (veja docs/SEGURANCA.md).")
    if app.config.get("DEMO"):
        # [back-06-demo-vercel] antes criava sempre instance/; na Vercel essa pasta é só leitura.
        os.makedirs(app.config["DEMO_PASTA"] or app.instance_path, exist_ok=True)

        if app.config["DEMO_PASTA"]:
            # Mesmo endereço que os templates já usam, mas lendo as fotos da pasta temporária.
            @app.route("/static/uploads/products/<path:nome>")
            def foto_demo(nome):
                # [back-20-banco-da-demo] a foto enviada pelo painel some quando o servidor desliga, mas a peça agora
                # continua no banco: mostra a textura de argila em vez de imagem quebrada.
                if not os.path.isfile(os.path.join(app.config["UPLOAD_FOLDER"], os.path.basename(nome))):
                    if os.path.basename(nome) != nome:
                        abort(404)
                    return send_from_directory(os.path.join(app.static_folder, "img", "demo"), "textura-argila.webp")
                return send_from_directory(app.config["UPLOAD_FOLDER"], nome, max_age=3600)

        @app.after_request
        def fora_do_google(resp):
            resp.headers["X-Robots-Tag"] = "noindex, nofollow"
            return resp

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    proteger(app)  # [back-27-seguranca]

    from . import models  # noqa: F401  (registra os modelos no SQLAlchemy)

    from .blueprints.shop import bp as shop_bp
    from .blueprints.cart import bp as cart_bp
    from .blueprints.checkout import bp as checkout_bp
    from .blueprints.auth import bp as auth_bp
    from .blueprints.admin import bp as admin_bp
    from .blueprints.payments import bp as payments_bp
    from .blueprints.envios import bp as envios_bp  # [back-23-etiqueta-no-painel]

    app.register_blueprint(shop_bp)
    app.register_blueprint(cart_bp, url_prefix="/carrinho")
    app.register_blueprint(checkout_bp, url_prefix="/checkout")
    app.register_blueprint(auth_bp, url_prefix="/conta")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(payments_bp, url_prefix="/pagamentos")
    app.register_blueprint(envios_bp, url_prefix="/envios")  # [back-23-etiqueta-no-painel]

    # Webhooks vêm do gateway, não de formulário: sem CSRF.
    csrf.exempt(payments_bp)
    csrf.exempt(envios_bp)  # [back-23-etiqueta-no-painel] aviso da SuperFrete, conferido pela assinatura

    from .services.cart_service import MAXIMO, CartService  # [back-30-correcoes-do-scan] + MAXIMO
    from .services.category_service import CategoryService  # [back-10-categorias]

    @app.context_processor
    def inject_cart():
        # [back-01-base-vitrine] antes devolvia só cart_count; agora também os dados da loja.
        # [back-10-categorias] + categorias_loja: menu, rodapé e início mostram as categorias do banco
        # (antes "Biojoias" e "Utilitários" estavam escritos direto nos templates). É uma função, para
        # só consultar o banco nas páginas que mostram o menu.
        return {"cart_count": CartService().count(), "loja": app.config["LOJA"],
                "categorias_loja": CategoryService().list_all, "maximo_por_peca": MAXIMO}  # [back-30-correcoes-do-scan] + maximo_por_peca

    from .utils.filters import brl, chegada, cpf, data_hora, mailto, status_pedido, telefone  # [back-30] + mailto  [back-17] + cpf, telefone  [back-19-data-de-entrega] + chegada
    app.add_template_filter(brl, "brl")
    app.add_template_filter(status_pedido, "status_pedido")  # [back-01-base-vitrine] novo
    app.add_template_filter(cpf, "cpf")  # [back-17-frete-e-dados-de-entrega]
    app.add_template_filter(telefone, "telefone")  # [back-17-frete-e-dados-de-entrega]
    app.add_template_filter(data_hora, "data_hora")  # [back-26-area-da-cliente]
    app.add_template_filter(mailto, "mailto")  # [back-30-correcoes-do-scan]
    app.add_template_filter(chegada, "chegada")  # [back-19-data-de-entrega]

    from .cli import register_cli
    register_cli(app)

    return app
