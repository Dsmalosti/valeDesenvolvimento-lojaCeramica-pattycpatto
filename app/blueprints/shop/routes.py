from flask import redirect, render_template, request, url_for  # [back-10-categorias] + redirect, url_for

from ...services.category_service import CategoryService  # [back-10-categorias] antes: Category direto
from ...services.product_service import ProductService
from ...services.promotion_service import PromotionService  # [back-12-promocoes]
from . import bp


# [back-01-base-vitrine] Antes, "/" era a listagem com filtro. Agora "/" é a Início
# (banner + destaques) e a listagem com filtro foi para "/loja" (shop.catalog).
@bp.route("/")
def index():
    products = ProductService().list_active()
    return render_template("shop/index.html", products=products,
                           categories=CategoryService().list_all())  # [back-10-categorias] antes em ordem alfabética


@bp.route("/loja")
def catalog():
    category = request.args.get("categoria")
    busca = (request.args.get("q") or "").strip()[:80]
    categories = CategoryService().list_all()  # [back-10-categorias] antes em ordem alfabética
    # [back-10-categorias] novo: link antigo de categoria excluída leva para a loja inteira, não para uma página vazia.
    if category and category not in [c.slug for c in categories]:
        return redirect(url_for("shop.catalog", q=busca or None))
    products = ProductService().list_active(category)
    if busca:  # filtro simples por nome e descrição, sem mexer no service
        termo = busca.lower()
        products = [p for p in products if termo in p.name.lower() or termo in (p.description or "").lower()]
    return render_template("shop/catalog.html", products=products,
                           categories=categories,
                           current=category, busca=busca)


# [back-12-promocoes] nova página: as peças em promoção hoje, separadas por promoção.
@bp.route("/promocoes")
def promotions():
    return render_template("shop/promotions.html", grupos=PromotionService().vitrine(),
                           categories=CategoryService().list_all())


@bp.route("/produto/<slug>")
def product_detail(slug):
    product = ProductService().get_by_slug(slug)
    # [back-01-base-vitrine] novo: "combina com" no pé da página do produto.
    related = [p for p in ProductService().list_active(
        product.category.slug if product.category else None) if p.id != product.id][:3]
    return render_template("shop/product.html", product=product, related=related)


# [back-01-base-vitrine] novo: página Sobre / Nossa história.
@bp.route("/sobre")
def about():
    return render_template("shop/about.html")


# [back-28-paginas-legais] novas: as três páginas que a lei pede. O texto fica em templates/legal/.
@bp.route("/privacidade")
def privacy():
    return render_template("legal/privacidade.html")


@bp.route("/termos")
def terms():
    return render_template("legal/termos.html")


@bp.route("/trocas")
def returns():
    # ?pedido=1016 vem da página do pedido: a mensagem do WhatsApp já sai com o número
    return render_template("legal/trocas.html", pedido=request.args.get("pedido", type=int))
