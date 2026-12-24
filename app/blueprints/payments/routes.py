from flask import abort, current_app, redirect, render_template_string, request, url_for

from ...models import Payment
from ...services.payment_service import PaymentService
from ...services.payments import PaymentError, PaymentNotification  # [back-24-pagamento-real] + PaymentError
from . import bp


@bp.route("/webhook", methods=["POST"])
def webhook():
    """Endpoint chamado pelo gateway (Mercado Pago etc.) quando o pagamento muda."""
    # [back-24-pagamento-real] novo: se a consulta falhar, responde 503 e o Mercado Pago avisa de novo (antes, o aviso se perdia)
    try:
        if not PaymentService().handle_webhook(request):
            abort(400)
    except PaymentError:
        abort(503)
    return "", 200


@bp.route("/fake/<external_id>", methods=["GET", "POST"])
def fake_pay(external_id):
    """Simula a página do gateway. Só existe com PAYMENT_PROVIDER=fake."""
    if current_app.config["PAYMENT_PROVIDER"] != "fake" or not current_app.config["PAGAMENTO_SIMULADO"]:  # [back-24-pagamento-real] + PAGAMENTO_SIMULADO
        abort(404)
    payment = Payment.query.filter_by(external_id=external_id).first_or_404()
    if request.method == "POST":
        PaymentService().apply_notification(
            "fake", PaymentNotification(external_id, "approved", {"simulado": True}))
        return redirect(url_for("checkout.result", order_id=payment.order_id))
    return render_template_string(
        '<h1>Pagamento simulado</h1><p>Pedido #{{ p.order_id }} — {{ p.amount_cents|brl }}</p>'
        '<form method="post"><button>Aprovar pagamento</button></form>', p=payment)
