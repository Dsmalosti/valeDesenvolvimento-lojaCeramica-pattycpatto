from flask import render_template, request

from ...models import Category
from ...services.product_service import ProductService
from . import bp


# [back-01-base-vitrine] Antes, "/" era a listagem com filtro. Agora "/" é a Início
# (banner + destaques) e a listagem com filtro foi para "/loja" (shop.catalog).
@bp.route("/")
def index():
    products = ProductService().list_active()
    return render_template("shop/index.html", products=products,
                           categories=Category.query.order_by(Category.name).all())


@bp.route("/loja")
def catalog():
    category = request.args.get("categoria")
    busca = (request.args.get("q") or "").strip()[:80]
    products = ProductService().list_active(category)
    if busca:  # filtro simples por nome e descrição, sem mexer no service
        termo = busca.lower()
        products = [p for p in products if termo in p.name.lower() or termo in (p.description or "").lower()]
    return render_template("shop/catalog.html", products=products,
                           categories=Category.query.order_by(Category.name).all(),
                           current=category, busca=busca)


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
