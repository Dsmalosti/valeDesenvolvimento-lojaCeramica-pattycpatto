import uuid

from flask import url_for

from .base import PaymentGateway, CheckoutSession, PaymentNotification


class FakeGateway(PaymentGateway):
    """Gateway de desenvolvimento: aprova tudo, sem chamar serviço externo."""
    name = "fake"

    def create_checkout(self, order) -> CheckoutSession:
        ext_id = f"fake-{uuid.uuid4().hex[:12]}"
        return CheckoutSession(
            external_id=ext_id,
            redirect_url=url_for("payments.fake_pay", external_id=ext_id),
            raw={"order_id": order.id},
        )

    def verify_webhook(self, request) -> bool:
        return True

    def parse_webhook(self, request) -> PaymentNotification | None:
        data = request.get_json(silent=True) or {}
        if "external_id" not in data:
            return None
        return PaymentNotification(data["external_id"], data.get("status", "approved"), data)
