from ..extensions import db
from ..models import Order, Payment, PaymentStatus
from .order_service import OrderService
from .payments import PaymentNotification, get_gateway


class PaymentService:
    """Orquestra pagamento: cria a cobrança no gateway e aplica o retorno do webhook."""

    def start_checkout(self, order: Order) -> str:
        gateway = get_gateway()
        session = gateway.create_checkout(order)
        db.session.add(Payment(
            order=order, provider=gateway.name, external_id=session.external_id,
            amount_cents=order.total_cents, raw_response=session.raw,
        ))
        db.session.commit()
        return session.redirect_url

    def handle_webhook(self, request) -> bool:
        gateway = get_gateway()
        if not gateway.verify_webhook(request):
            return False
        notification = gateway.parse_webhook(request)
        if notification is not None:  # None = evento que não nos interessa
            self.apply_notification(gateway.name, notification)
        return True

    def apply_notification(self, provider: str, notification: PaymentNotification) -> None:
        payment = (Payment.query
                   .filter_by(provider=provider, external_id=notification.external_id)
                   .order_by(Payment.id.desc()).first())
        if payment is None:
            return

        payment.status = PaymentStatus(notification.status)
        payment.raw_response = notification.raw
        db.session.commit()

        if payment.status == PaymentStatus.APPROVED:
            OrderService().mark_paid(payment.order)
