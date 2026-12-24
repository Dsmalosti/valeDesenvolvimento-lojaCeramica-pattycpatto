from flask import abort, flash, redirect, render_template, request, url_for

from ...services.cart_service import CartService
from . import bp


@bp.route("/")
def view():
    cart = CartService()
    return render_template("cart/cart.html", items=cart.items(), total_cents=cart.total_cents())


@bp.route("/adicionar/<int:product_id>", methods=["POST"])
def add(product_id):
    resultado = CartService().add(product_id, request.form.get("quantity", 1, type=int))  # [back-27-seguranca] antes: int(...), que dava erro 500 com texto
    if not resultado:  # [back-30-correcoes-do-scan] novo: peça que não existe ou saiu da loja
        abort(404)
    flash(resultado if isinstance(resultado, str) else "Produto adicionado ao carrinho.")  # [back-30] antes: sempre "adicionado"
    return redirect(url_for("cart.view"))


@bp.route("/atualizar/<int:product_id>", methods=["POST"])
def update(product_id):
    CartService().update(product_id, request.form.get("quantity", 0, type=int))  # [back-27-seguranca]
    return redirect(url_for("cart.view"))
