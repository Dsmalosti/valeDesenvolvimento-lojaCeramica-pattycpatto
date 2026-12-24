import time

from flask import current_app

from ..extensions import db
from ..models import Order, OrderStatus, Payment, PaymentStatus
from ..utils.filters import brl
from .order_service import OrderService
from .payments import PaymentNotification, get_gateway


class PaymentService:
    """Orquestra pagamento: cria a cobrança no gateway e aplica o retorno do webhook."""

    def start_checkout(self, order: Order) -> str:
        gateway = get_gateway()
        # [back-24-pagamento-real] novo: quem volta para pagar usa o mesmo link enquanto ele vale, para não pagar duas cobranças.
        payment = next((p for p in order.payments if p.provider == gateway.name), None)
        dados = (payment.raw_response or {}) if payment else {}
        if dados.get("link") and dados.get("vence", 0) > time.time() + 60:
            return dados["link"]
        session = gateway.create_checkout(order)
        if payment is None or payment.external_id != session.external_id:
            payment = Payment(order=order, provider=gateway.name, external_id=session.external_id, amount_cents=order.total_cents)
            db.session.add(payment)
            dados = {}
        payment.raw_response = {**dados, **session.raw}  # [back-24-pagamento-real] mantém o histórico dos pagamentos anteriores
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

    # [back-24-pagamento-real] novo: pergunta ao gateway, para quando o aviso atrasa ou se perde
    def conferir(self, order: Order) -> None:
        gateway = get_gateway()
        for payment in [p for p in order.payments if p.provider == gateway.name]:
            for notification in gateway.consultar(payment.external_id):
                self.apply_notification(gateway.name, notification)

    def apply_notification(self, provider: str, notification: PaymentNotification) -> None:
        # [back-24-pagamento-real] + with_for_update: dois avisos juntos não apagam um ao outro
        payment = (Payment.query
                   .filter_by(provider=provider, external_id=notification.external_id)
                   .order_by(Payment.id.desc()).with_for_update().populate_existing().first())
        if payment is None:
            db.session.rollback()
            return

        # [back-24-pagamento-real] antes: a situação era a do último aviso. Um cartão recusado que chegasse atrasado apagava o Pix aprovado,
        # e o valor pago não era conferido. Agora a situação sai do conjunto de pagamentos do pedido.
        if notification.detalhe:
            dados = dict(payment.raw_response or {})
            dados["pagamentos"] = {**dados.get("pagamentos", {}), notification.detalhe["id"]: notification.detalhe}
            payment.raw_response = dados
            payment.status = self._situacao(dados["pagamentos"].values(), payment.amount_cents)
            if payment.status != PaymentStatus.APPROVED and notification.status == "approved":
                current_app.logger.error("Pagamento: valor diferente do pedido %s.", payment.order_id)
        else:
            payment.status = PaymentStatus(notification.status)
            payment.raw_response = notification.raw
        db.session.commit()

        if payment.status == PaymentStatus.APPROVED:
            OrderService().mark_paid(payment.order)
        elif payment.status == PaymentStatus.REFUNDED:
            OrderService().mark_refunded(payment.order)  # [back-24-pagamento-real] antes: o pedido continuava "pago"

    # [back-24-pagamento-real] novo
    @staticmethod
    def _situacao(pagamentos, total_cents: int) -> PaymentStatus:
        inteiros = {p["situacao"] for p in pagamentos if p["centavos"] >= total_cents and p["moeda"] == "BRL"}
        todos = {p["situacao"] for p in pagamentos}
        if "approved" in inteiros:
            return PaymentStatus.APPROVED
        if "refunded" in inteiros:
            return PaymentStatus.REFUNDED
        return PaymentStatus.REJECTED if todos == {"rejected"} else PaymentStatus.PENDING

    # [back-24-pagamento-real] novo: o que a Patricia precisa resolver neste pedido. Vazio = tudo certo.
    @staticmethod
    def avisos(order: Order) -> list[str]:
        textos = []
        for payment in order.payments:
            lista = list((payment.raw_response or {}).get("pagamentos", {}).values())
            aprovados = [p for p in lista if p["situacao"] == "approved"]
            certos = [p for p in aprovados if p["centavos"] >= payment.amount_cents and p["moeda"] == "BRL"]
            if payment.status == PaymentStatus.APPROVED and order.status == OrderStatus.CANCELLED:
                textos.append("A cliente pagou, mas o pedido está cancelado. Devolva o dinheiro no Mercado Pago ou volte o pedido para Pago.")
            if len(certos) > 1:
                textos.append("A cliente pagou duas vezes. Devolva um dos pagamentos no Mercado Pago.")
            for p in aprovados:
                if p not in certos:
                    textos.append(f"A cliente pagou {brl(p['centavos'])}, mas o pedido é de {brl(payment.amount_cents)}. Confira no Mercado Pago antes de enviar.")
                if p["original"] == "in_mediation":
                    textos.append("A cliente abriu uma reclamação no Mercado Pago. Responda por lá.")
            if payment.status == PaymentStatus.REFUNDED and order.label_status in ("pending", "released"):
                textos.append("O dinheiro foi devolvido. Cancele também a etiqueta na SuperFrete.")
        if order.status == OrderStatus.PAID:
            textos += [f"{i.product_name} foi vendida a mais. Combine com a cliente ou devolva o dinheiro." for i in order.items if i.product.stock < 0]
        return textos

    # [back-24-pagamento-real] novo: pedidos com aviso, para a tela "Hoje"
    def pedidos_com_aviso(self) -> list[tuple[Order, str]]:
        recentes = Order.query.order_by(Order.id.desc()).limit(200)
        return [(o, avisos[0]) for o in recentes if (avisos := self.avisos(o))]
