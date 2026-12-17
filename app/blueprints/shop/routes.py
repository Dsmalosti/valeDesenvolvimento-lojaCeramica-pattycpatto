from flask import render_template, request

from ...models import Category
from ...services.product_service import ProductService
from . import bp


@bp.route("/")
def index():
    category = request.args.get("categoria")
    products = ProductService().list_active(category)
    return render_template("shop/index.html", products=products,
                           categories=Category.query.order_by(Category.name).all())


@bp.route("/produto/<slug>")
def product_detail(slug):
    return render_template("shop/product.html", product=ProductService().get_by_slug(slug))
