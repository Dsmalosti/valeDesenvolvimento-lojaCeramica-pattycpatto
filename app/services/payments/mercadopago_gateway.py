import hashlib
import hmac

import mercadopago
from flask import url_for

from .base import PaymentGateway, CheckoutSession, PaymentNotification


class MercadoPagoGateway(PaymentGateway):
    """Checkout Pro do Mercado Pago (cartão, Pix e boleto na página do MP)."""
    name = "mercadopago"

    def __init__(self, config):
        super().__init__(config)
        self.sdk = mercadopago.SDK(config["MERCADOPAGO_ACCESS_TOKEN"])

    def create_checkout(self, order) -> CheckoutSession:
        base = self.config["BASE_URL"].rstrip("/")
        preference = {
            "items": [
                {
                    "id": str(item.product_id),
                    "title": item.product_name,
                    "quantity": item.quantity,
                    "currency_id": "BRL",
                    "unit_price": item.unit_price_cents / 100,
                }
                for item in order.items
            ],
            "payer": {"name": order.customer_name, "email": order.customer_email},
            "external_reference": str(order.id),
            "back_urls": {
                "success": base + url_for("checkout.result", order_id=order.id),
                "pending": base + url_for("checkout.result", order_id=order.id),
                "failure": base + url_for("checkout.result", order_id=order.id),
            },
            "auto_return": "approved",
            "notification_url": base + url_for("payments.webhook"),
        }
        # [back-17-frete-e-dados-de-entrega] novo: o frete vai como um item, para a soma bater com o total do pedido.
        if order.shipping_cents:
            preference["items"].append({
                "id": "frete", "title": f"Entrega {order.shipping_service}", "quantity": 1,
                "currency_id": "BRL", "unit_price": order.shipping_cents / 100,
            })
        result = self.sdk.preference().create(preference)
        resp = result["response"]
        if result["status"] not in (200, 201):
            raise RuntimeError(f"Mercado Pago recusou a preferência: {resp}")
        # O pagamento real ainda não existe: guardamos o id do pedido como referência.
        return CheckoutSession(external_id=str(order.id), redirect_url=resp["init_point"], raw=resp)

    def verify_webhook(self, request) -> bool:
        secret = self.config.get("MERCADOPAGO_WEBHOOK_SECRET")
        if not secret:
            return False
        signature = request.headers.get("x-signature", "")
        request_id = request.headers.get("x-request-id", "")
        parts = dict(p.strip().split("=", 1) for p in signature.split(",") if "=" in p)
        data_id = request.args.get("data.id", "")
        manifest = f"id:{data_id.lower()};request-id:{request_id};ts:{parts.get('ts', '')};"
        expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, parts.get("v1", ""))

    def parse_webhook(self, request) -> PaymentNotification | None:
        body = request.get_json(silent=True) or {}
        if body.get("type") != "payment":
            return None
        payment_id = (body.get("data") or {}).get("id") or request.args.get("data.id")
        # Sempre consulta o status no MP em vez de confiar no corpo do webhook.
        info = self.sdk.payment().get(payment_id)["response"]
        status_map = {"approved": "approved", "rejected": "rejected", "cancelled": "rejected",
                      "refunded": "refunded", "charged_back": "refunded"}
        return PaymentNotification(
            external_id=str(info.get("external_reference")),
            status=status_map.get(info.get("status"), "pending"),
            raw=info,
        )
