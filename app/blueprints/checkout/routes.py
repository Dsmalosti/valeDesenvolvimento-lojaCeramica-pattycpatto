from flask import flash, redirect, render_template, request, session, url_for  # [back-17] + request  [back-18-compra-aprovada] + session
from flask_login import current_user

from ...extensions import db
from ...models import Order
from ...services.cart_service import CartService
from ...services.order_service import OrderService, OutOfStockError
from ...services.payment_service import PaymentService
from ...services.shipping_service import ShippingError, ShippingService  # [back-17-frete-e-dados-de-entrega]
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

    # [back-17-frete-e-dados-de-entrega] antes: pedido criado sem frete. Agora só segue com uma entrega que veio da cotação.
    frete = ShippingService()
    valido = form.validate_on_submit()
    entrega = frete.chosen(form.cep.data, items, form.shipping.data) if form.is_submitted() else None

    if valido and entrega:
        try:
            order = OrderService().create_from_cart(
                items, {"name": form.name.data, "email": form.email.data,
                        "cpf": form.cpf.data, "phone": form.phone.data,  # [back-17-frete-e-dados-de-entrega]
                        "ship_to": form.destino,  # [back-23-etiqueta-no-painel]
                        "address": form.endereco},  # [back-16-endereco-e-previa] antes: form.address.data
                user=current_user if current_user.is_authenticated else None,
                shipping=entrega,  # [back-17-frete-e-dados-de-entrega]
            )
        except OutOfStockError as exc:
            flash(str(exc))
            return redirect(url_for("cart.view"))
        cart.clear()
        # [back-18-compra-aprovada] lembra, neste navegador, quais pedidos são desta pessoa (os 20 últimos)
        session["pedidos"] = (session.get("pedidos", []) + [order.id])[-20:]
        return redirect(PaymentService().start_checkout(order))

    # [back-17-frete-e-dados-de-entrega] o formulário voltou com erro: mostra as entregas de novo, já com a escolhida marcada
    opcoes, erro_frete = [], None
    if form.is_submitted() and not form.cep.errors:
        try:
            opcoes = frete.quote(form.cep.data, items)
            if not entrega:
                erro_frete = "Confira a entrega escolhida antes de ir para o pagamento."
        except ShippingError as exc:
            erro_frete = str(exc)
    return render_template("checkout/checkout.html", form=form, items=items,
                           total_cents=cart.total_cents(), opcoes=opcoes, erro_frete=erro_frete,
                           escolhida=form.shipping.data, frete_demo=frete.is_demo)


# [back-17-frete-e-dados-de-entrega] novo: devolve o pedacinho de HTML com as entregas do CEP.
# [back-19-data-de-entrega] antes a sacola também usava; agora o frete só aparece aqui no fechamento.
# É POST para o CEP não ficar registrado em endereços e históricos.
@bp.route("/frete", methods=["POST"])
def shipping_options():
    frete = ShippingService()
    opcoes, erro = [], None
    try:
        opcoes = frete.quote(request.form.get("cep", ""), CartService().items())
    except ShippingError as exc:
        erro = str(exc)
    return render_template("checkout/_frete.html", opcoes=opcoes, erro_frete=erro,
                           escolhida=request.form.get("escolhida"), frete_demo=frete.is_demo)


@bp.route("/pedido/<int:order_id>")
def result(order_id):
    # O status exibido vem do banco (atualizado pelo webhook), não da URL de retorno.
    order = db.get_or_404(Order, order_id)
    # [back-18-compra-aprovada] antes: qualquer um que trocasse o número no endereço via o nome e o total do pedido.
    # Agora os dados só aparecem para quem comprou (neste navegador ou logado) e para a Patricia.
    # Os outros veem só a situação, porque o banco pode abrir a volta do Pix em outro navegador.
    meu = order.id in session.get("pedidos", []) or (
        current_user.is_authenticated and (current_user.is_admin or order.user_id == current_user.id))
    return render_template("checkout/result.html", order=order, meu=meu)
