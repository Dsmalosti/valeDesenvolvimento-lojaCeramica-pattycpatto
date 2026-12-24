from abc import ABC, abstractmethod
from dataclasses import dataclass


# [back-24-pagamento-real] novo: o serviço de pagamento falhou. A mensagem já serve para mostrar na tela.
class PaymentError(Exception):
    pass


@dataclass
class CheckoutSession:
    external_id: str     # id da preferência/sessão no gateway
    redirect_url: str    # para onde mandar o cliente pagar
    raw: dict


@dataclass
class PaymentNotification:
    external_id: str     # id que liga ao nosso Payment
    status: str          # "approved" | "pending" | "rejected" | "refunded"
    raw: dict
    # [back-24-pagamento-real] novo: resumo de UM pagamento. O mesmo pedido pode ter vários (cartão recusado, depois Pix).
    detalhe: dict | None = None


class PaymentGateway(ABC):
    name: str = ""

    def __init__(self, config):
        self.config = config

    @abstractmethod
    def create_checkout(self, order) -> CheckoutSession:
        """Cria a cobrança no gateway e devolve a URL de pagamento."""

    @abstractmethod
    def verify_webhook(self, request) -> bool:
        """Confere a assinatura do webhook. Nunca confie no payload sem isso."""

    @abstractmethod
    def parse_webhook(self, request) -> PaymentNotification | None:
        """Lê o webhook e consulta o status real no gateway."""

    # [back-24-pagamento-real] novo: serve quando o aviso do gateway atrasa ou se perde
    def consultar(self, external_id: str) -> list[PaymentNotification]:
        """Pergunta ao gateway todos os pagamentos daquela cobrança."""
        return []
