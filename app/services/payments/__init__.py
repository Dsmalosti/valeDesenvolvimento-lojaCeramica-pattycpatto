from flask import current_app

from .base import PaymentGateway, CheckoutSession, PaymentError, PaymentNotification
from .fake import FakeGateway
from .mercadopago_gateway import MercadoPagoGateway

_GATEWAYS = {
    "fake": FakeGateway,
    "mercadopago": MercadoPagoGateway,
}


def get_gateway() -> PaymentGateway:
    """Devolve o gateway configurado em PAYMENT_PROVIDER.
    Para trocar de provedor (Stripe, PagSeguro...), basta criar outra classe
    que implemente PaymentGateway e registrá-la em _GATEWAYS."""
    name = current_app.config["PAYMENT_PROVIDER"]
    # [back-24-pagamento-real] novo: o pagamento simulado aprova tudo. No site de verdade, qualquer pessoa levaria peças de graça.
    if name == "fake" and not current_app.config["PAGAMENTO_SIMULADO"]:
        current_app.logger.error("PAYMENT_PROVIDER=fake não funciona no site de verdade.")
        raise PaymentError("O pagamento está fora do ar. Fale com a Patricia pelo WhatsApp.")
    return _GATEWAYS[name](current_app.config)


__all__ = ["get_gateway", "PaymentGateway", "CheckoutSession", "PaymentError", "PaymentNotification"]
