from flask import current_app

from .base import PaymentGateway, CheckoutSession, PaymentNotification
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
    return _GATEWAYS[name](current_app.config)


__all__ = ["get_gateway", "PaymentGateway", "CheckoutSession", "PaymentNotification"]
