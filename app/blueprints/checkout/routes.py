from flask import flash, redirect, render_template, url_for
from flask_login import current_user

from ...extensions import db
from ...models import Order
from ...services.cart_service import CartService
from ...services.order_service import OrderService, OutOfStockError
from ...services.payment_service import PaymentService
from . import bp
from .forms import CheckoutForm


@bp.route("/", methods=["GET", "POST"])
def start():
    cart = CartService()
    items = cart.items()
    if not items:
        flash("Seu carrinho está vazio.")
        return redirect(url_for("shop.index"))

    form = CheckoutForm()
    if current_user.is_authenticated and not form.is_submitted():
        form.name.data, form.email.data = current_user.name, current_user.email

    if form.validate_on_submit():
        try:
            order = OrderService().create_from_cart(
                items, {"name": form.name.data, "email": form.email.data,
                        "address": form.endereco},  # [back-16-endereco-e-previa] antes: form.address.data
                user=current_user if current_user.is_authenticated else None,
            )
        except OutOfStockError as exc:
            flash(str(exc))
            return redirect(url_for("cart.view"))
        cart.clear()
        return redirect(PaymentService().start_checkout(order))

    return render_template("checkout/checkout.html", form=form, items=items,
                           total_cents=cart.total_cents())


@bp.route("/pedido/<int:order_id>")
def result(order_id):
    # O status exibido vem do banco (atualizado pelo webhook), não da URL de retorno.
    order = db.get_or_404(Order, order_id)
    return render_template("checkout/result.html", order=order)
