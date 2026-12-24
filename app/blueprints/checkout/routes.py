import time  # [back-24-pagamento-real]

from flask import abort, flash, redirect, render_template, request, session, url_for  # [back-17] + request  [back-18-compra-aprovada] + session
from flask_login import current_user

from ...extensions import db
from ...models import Order, OrderStatus, PaymentStatus  # [back-24-pagamento-real] + OrderStatus, PaymentStatus
from ...services.cart_service import CartService
from ...services.email_service import EmailService  # [back-25-emails]
from ...services.order_service import MuitosPedidosError, OrderService, OutOfStockError  # [back-30-correcoes-do-scan] + MuitosPedidosError
from ...services.payment_service import PaymentService
from ...services.payments import PaymentError  # [back-24-pagamento-real]
from ...services.shipping_service import ShippingError, ShippingService  # [back-17-frete-e-dados-de-entrega]
from ...utils.limites import ip, tentar  # [back-27-seguranca]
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
        # [back-26-area-da-cliente] novo: os dados da última compra feita com esta conta
        ultimo = (Order.query.filter(Order.user_id == current_user.id, Order.customer_cpf.isnot(None))
                  .order_by(Order.id.desc()).first())
        if ultimo:
            form.preencher(ultimo)

    # [back-17-frete-e-dados-de-entrega] antes: pedido criado sem frete. Agora só segue com uma entrega que veio da cotação.
    frete = ShippingService()
    valido = form.validate_on_submit()
    entrega = frete.chosen(form.cep.data, items, form.shipping.data) if form.is_submitted() else None

    if valido and entrega:
        # [back-27-seguranca] novo: cada pedido guarda peças por 60 minutos. Sem limite, um robô deixava a loja "esgotada".
        # [back-30-correcoes-do-scan] + "pecas": 30 unidades por hora. Contar só os pedidos deixava um pedido grande segurar tudo.
        if not (tentar("pedido", ip(), 20, 60) and tentar("pecas", ip(), 30, 60, sum(i["quantity"] for i in items))):
            abort(429)
        try:
            order = OrderService().create_from_cart(
                items, {"name": form.name.data, "email": form.email.data,
                        "cpf": form.cpf.data, "phone": form.phone.data,  # [back-17-frete-e-dados-de-entrega]
                        "ship_to": form.destino,  # [back-23-etiqueta-no-painel]
                        "address": form.endereco},  # [back-16-endereco-e-previa] antes: form.address.data
                user=current_user if current_user.is_authenticated else None,
                shipping=entrega,  # [back-17-frete-e-dados-de-entrega]
                meus=session.get("pedidos", []),  # [back-24-pagamento-real]
            )
        except (OutOfStockError, MuitosPedidosError) as exc:  # [back-30-correcoes-do-scan] + MuitosPedidosError
            flash(str(exc))
            return redirect(url_for("cart.view"))
        cart.clear()
        # [back-18-compra-aprovada] lembra, neste navegador, quais pedidos são desta pessoa (os 20 últimos)
        session["pedidos"] = (session.get("pedidos", []) + [order.id])[-20:]
        return _pagar(order)  # [back-24-pagamento-real] antes: se o Mercado Pago falhasse, a página dava erro com a sacola já vazia

    # [back-17-frete-e-dados-de-entrega] o formulário voltou com erro: mostra as entregas de novo, já com a escolhida marcada
    opcoes, erro_frete = [], None
    if form.is_submitted() and not form.cep.errors:
        try:
            # [back-30-correcoes-do-scan] novo: o mesmo limite de /frete. Por aqui dava para gastar a cota da SuperFrete à vontade.
            if not tentar("frete", ip(), 60, 10):
                raise ShippingError("Muitos cálculos de entrega seguidos. Espere alguns minutos e tente de novo.")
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
    if not tentar("frete", ip(), 60, 10):  # [back-27-seguranca] cada consulta gasta a cota da SuperFrete
        abort(429)
    frete = ShippingService()
    opcoes, erro = [], None
    try:
        opcoes = frete.quote(request.form.get("cep", ""), CartService().items())
    except ShippingError as exc:
        erro = str(exc)
    return render_template("checkout/_frete.html", opcoes=opcoes, erro_frete=erro,
                           escolhida=request.form.get("escolhida"), frete_demo=frete.is_demo)


# [back-24-pagamento-real] novas: levar para o pagamento, e tentar de novo num pedido que ficou sem pagar
def _pagar(order):
    try:
        return redirect(PaymentService().start_checkout(order))
    except PaymentError as erro:
        flash(str(erro))
        return redirect(url_for("checkout.result", order_id=order.id))


@bp.route("/pedido/<int:order_id>/pagar", methods=["POST"])
def pay_again(order_id):
    order = db.get_or_404(Order, order_id)
    if not _e_meu(order):
        abort(404)
    if order.status != OrderStatus.PENDING:
        return redirect(url_for("checkout.result", order_id=order.id))
    if not tentar("pagar", str(order.id), 10, 10):  # [back-30-correcoes-do-scan] novo: cada clique pode criar uma cobrança no Mercado Pago
        abort(429)
    try:
        OrderService().conferir_estoque([(i.product, i.quantity) for i in order.items], session.get("pedidos", []) + [order.id])
    except OutOfStockError as erro:
        flash(str(erro))
        return redirect(url_for("checkout.result", order_id=order.id))
    return _pagar(order)


def _e_meu(order) -> bool:
    return order.id in session.get("pedidos", []) or (
        current_user.is_authenticated and (current_user.is_admin or order.user_id == current_user.id))


# [back-26-area-da-cliente] novo: endereço e CPF não ficam na memória do navegador. Depois de sair, o "voltar" não mostra o pedido.
@bp.after_request
def sem_copia(resposta):
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@bp.route("/pedido/<int:order_id>")
def result(order_id):
    # O status exibido vem do banco (atualizado pelo webhook), não da URL de retorno.
    order = db.get_or_404(Order, order_id)
    # [back-18-compra-aprovada] antes: qualquer um que trocasse o número no endereço via o nome e o total do pedido.
    # Agora os dados só aparecem para quem comprou (neste navegador ou logado) e para a Patricia.
    # Os outros veem só a situação, porque o banco pode abrir a volta do Pix em outro navegador.
    meu = _e_meu(order)  # [back-24-pagamento-real] a conta foi para _e_meu, usada também em pay_again
    # [back-24-pagamento-real] novo: não depende só do aviso. A página pergunta ao Mercado Pago, no máximo a cada 20 segundos.
    if meu and order.status == OrderStatus.PENDING and time.time() - session.get("conferido", 0) > 20 \
            and tentar("conferir", str(order.id), 1, 20 / 60):  # [back-30-correcoes-do-scan] + tentar: o "conferido" fica no navegador, e bastava repetir um cookie antigo
        session["conferido"] = int(time.time())
        try:
            PaymentService().conferir(order)
        except PaymentError:
            pass  # já foi para o registro; a página mostra "aguardando"
    recusado = order.status == OrderStatus.PENDING and any(p.status == PaymentStatus.REJECTED for p in order.payments)
    return render_template("checkout/result.html", order=order, meu=meu, recusado=recusado, avisa_email=EmailService().ativo)  # [back-24-pagamento-real] + recusado  [back-25-emails] + avisa_email
