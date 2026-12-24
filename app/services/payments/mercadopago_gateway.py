import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import mercadopago
from flask import current_app, url_for
from mercadopago.config import RequestOptions

from .base import PaymentGateway, CheckoutSession, PaymentError, PaymentNotification

FALHOU = "Não deu para abrir o pagamento agora. Tente de novo em instantes."
BRASILIA = timezone(timedelta(hours=-3))
# [back-24-pagamento-real] + in_mediation: a cliente reclamou, mas o dinheiro ainda não voltou
SITUACOES = {"approved": "approved", "in_mediation": "approved", "rejected": "rejected", "cancelled": "rejected",
             "refunded": "refunded", "charged_back": "refunded"}


class MercadoPagoGateway(PaymentGateway):
    """Checkout Pro do Mercado Pago (cartão e Pix na página do MP)."""
    name = "mercadopago"

    def __init__(self, config):
        super().__init__(config)
        # [back-24-pagamento-real] antes: tempo padrão de 60 s. O Mercado Pago espera a resposta do aviso por 22 s.
        self.sdk = mercadopago.SDK(config["MERCADOPAGO_ACCESS_TOKEN"],
                                   request_options=RequestOptions(connection_timeout=8.0, max_retries=1))

    # [back-24-pagamento-real] novo: um lugar só para falar com o Mercado Pago. Antes, uma resposta de erro era lida como se fosse pagamento.
    def _pedir(self, acao, *dados) -> dict:
        if not self.config["MERCADOPAGO_ACCESS_TOKEN"]:
            current_app.logger.error("Pagamento: falta MERCADOPAGO_ACCESS_TOKEN.")
            raise PaymentError(FALHOU)
        try:
            resultado = acao(*dados)
        except Exception as erro:  # rede, tempo esgotado ou erro do serviço: a biblioteca usa vários tipos
            current_app.logger.error("Pagamento: o Mercado Pago falhou (%s).", type(erro).__name__)
            raise PaymentError(FALHOU) from erro
        if resultado["status"] not in (200, 201) or not isinstance(resultado["response"], dict):
            # Só o código: a resposta pode repetir dados da cliente.
            current_app.logger.error("Pagamento: o Mercado Pago recusou o pedido (%s).", resultado["status"])
            raise PaymentError(FALHOU)
        return resultado["response"]

    def create_checkout(self, order) -> CheckoutSession:
        base = self.config["BASE_URL"].rstrip("/")
        volta = base + url_for("checkout.result", order_id=order.id)
        vence = datetime.now(BRASILIA) + timedelta(minutes=self.config["MINUTOS_PARA_PAGAR"])
        # [back-24-pagamento-real] antes: só o número do pedido. Com o trecho sorteado, um pagamento antigo ou de teste
        # com o mesmo número nunca é confundido com este. Quem tenta de novo continua com a mesma referência.
        referencia = next((p.external_id for p in order.payments if p.provider == self.name), None)
        referencia = referencia or f"pedido-{order.id}-{secrets.token_hex(6)}"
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
            "external_reference": referencia,
            "back_urls": {"success": volta, "pending": volta, "failure": volta},
            "statement_descriptor": "PATTYCPATTO",  # [back-24-pagamento-real] nome na fatura do cartão
            # [back-24-pagamento-real] sem boleto: ele leva dias, e a peça só fica guardada pelo tempo de pagar
            "payment_methods": {"excluded_payment_types": [{"id": "ticket"}]},
            # [back-24-pagamento-real] o link e o Pix vencem junto com a reserva da peça
            "expires": True, "expiration_date_to": vence.isoformat(timespec="milliseconds"),
            "date_of_expiration": vence.isoformat(timespec="milliseconds"),
        }
        # [back-24-pagamento-real] antes iam sempre. O Mercado Pago recusa estes dois quando o site está em http (no computador de quem programa).
        if base.startswith("https://"):
            preference["auto_return"] = "approved"
            preference["notification_url"] = base + url_for("payments.webhook") + "?source_news=webhooks"
        # [back-17-frete-e-dados-de-entrega] novo: o frete vai como um item, para a soma bater com o total do pedido.
        if order.shipping_cents:
            preference["items"].append({
                "id": "frete", "title": f"Entrega {order.shipping_service}", "quantity": 1,
                "currency_id": "BRL", "unit_price": order.shipping_cents / 100,
            })
        resp = self._pedir(self.sdk.preference().create, preference)
        # [back-24-pagamento-real] antes guardava a resposta inteira, com nome e e-mail. Agora só o necessário para pagar de novo.
        return CheckoutSession(external_id=referencia, redirect_url=resp["init_point"],
                               raw={"preferencia": resp.get("id"), "link": resp["init_point"], "vence": vence.timestamp()})

    def verify_webhook(self, request) -> bool:
        secret = self.config.get("MERCADOPAGO_WEBHOOK_SECRET")
        if not secret:
            return False
        parts = dict(p.strip().split("=", 1) for p in request.headers.get("x-signature", "").split(",") if "=" in p)
        # [back-24-pagamento-real] a documentação manda tirar do texto assinado o que não veio no aviso (antes ia vazio)
        campos = (("id", request.args.get("data.id", "").lower()), ("request-id", request.headers.get("x-request-id", "")),
                  ("ts", parts.get("ts", "")))
        manifest = "".join(f"{nome}:{valor};" for nome, valor in campos if valor)
        expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
        # [back-24-pagamento-real] .encode(): sem ele, uma assinatura com acento derrubava a página
        return hmac.compare_digest(expected.encode(), parts.get("v1", "").encode())

    def parse_webhook(self, request) -> PaymentNotification | None:
        body = request.get_json(silent=True)
        # [back-24-pagamento-real] antes usava o número do corpo, que não é assinado. O do endereço é.
        payment_id = request.args.get("data.id", "")
        if not isinstance(body, dict) or body.get("type") != "payment" or not payment_id.isdigit():
            return None
        # Sempre consulta o status no MP em vez de confiar no corpo do webhook.
        return self._ler(self._pedir(self.sdk.payment().get, payment_id))

    # [back-24-pagamento-real] novo
    def consultar(self, external_id: str) -> list[PaymentNotification]:
        achados = self._pedir(self.sdk.payment().search, {"external_reference": external_id}).get("results") or []
        return [self._ler(p) for p in achados if p.get("external_reference") == external_id]

    # [back-24-pagamento-real] novo: guarda só o que o painel usa. Antes ia tudo para o banco: CPF, e-mail e dados do cartão.
    @staticmethod
    def _ler(info: dict) -> PaymentNotification:
        detalhe = {
            "id": str(info["id"]), "situacao": SITUACOES.get(info.get("status"), "pending"), "original": info.get("status"),
            "centavos": round(float(info.get("transaction_amount") or 0) * 100), "moeda": info.get("currency_id"),
            "devolvido": round(float(info.get("transaction_amount_refunded") or 0) * 100),
            "meio": info.get("payment_type_id"), "teste": info.get("live_mode") is False,
        }
        return PaymentNotification(external_id=str(info.get("external_reference")), status=detalhe["situacao"],
                                   raw={}, detalhe=detalhe)

    # [back-24-pagamento-real] novo: usado pelo comando "flask conferir-mercadopago". Só lê.
    def conta(self) -> dict:
        return self._pedir(self.sdk.user().get)
