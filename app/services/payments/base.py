from abc import ABC, abstractmethod
from dataclasses import dataclass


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
