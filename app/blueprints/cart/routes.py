from flask import flash, redirect, render_template, request, url_for

from ...services.cart_service import CartService
from . import bp


@bp.route("/")
def view():
    cart = CartService()
    return render_template("cart/cart.html", items=cart.items(), total_cents=cart.total_cents())


@bp.route("/adicionar/<int:product_id>", methods=["POST"])
def add(product_id):
    CartService().add(product_id, int(request.form.get("quantity", 1)))
    flash("Produto adicionado ao carrinho.")
    return redirect(url_for("cart.view"))


@bp.route("/atualizar/<int:product_id>", methods=["POST"])
def update(product_id):
    CartService().update(product_id, int(request.form.get("quantity", 0)))
    return redirect(url_for("cart.view"))
