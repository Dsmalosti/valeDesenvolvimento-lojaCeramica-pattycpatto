# [back-23-etiqueta-no-painel] Arquivo novo: etiqueta e rastreio pela SuperFrete.
# O site cria a etiqueta "aguardando pagamento". Quem paga é a Patricia, na conta dela: nada aqui gasta dinheiro.
import hashlib
import hmac
import json
import re
from urllib.parse import quote, urlparse

from flask import current_app

from ..extensions import db
from ..models import Order, OrderStatus
from .email_service import EmailService  # [back-25-emails]
from .shipping_service import ShippingService

SITUACOES = {"pending", "released", "posted", "delivered", "cancelled"}
FALHOU = "A SuperFrete não respondeu. Tente de novo em instantes."
# Dados de quem envia: (nome na SuperFrete, variável de ambiente, obrigatório, limite de letras)
REMETENTE = [("name", "REMETENTE_NOME", True, 50), ("address", "REMETENTE_RUA", True, 50),
             ("number", "REMETENTE_NUMERO", False, 10), ("complement", "REMETENTE_COMPLEMENTO", False, 20),
             ("district", "REMETENTE_BAIRRO", True, 60), ("city", "REMETENTE_CIDADE", True, 50),
             ("state_abbr", "REMETENTE_ESTADO", True, 2), ("postal_code", "LOJA_CEP", True, 9),
             ("document", "REMETENTE_DOCUMENTO", False, 18)]


class LabelError(Exception):
    """Mensagem já pronta para mostrar à Patricia."""


class LabelService:
    def __init__(self):
        self.config = current_app.config
        self.superfrete = ShippingService()

    @property
    def is_demo(self) -> bool:
        return self.superfrete.is_demo

    @property
    def link_pagamento(self) -> str:
        teste = "sandbox" in self.config["SUPERFRETE_URL"]
        return f"https://{'sandbox' if teste else 'web'}.superfrete.com/#/minhas-etiquetas"

    @staticmethod
    def tem_dados(order: Order) -> bool:
        """Pedido feito antes desta etapa não tem o endereço em campos: a etiqueta dele é feita na SuperFrete."""
        return bool(order.ship_to and order.shipping_box and order.shipping_service_id and order.customer_cpf)

    # ---------- Ações da Patricia ----------
    def criar(self, order_id: int) -> Order:
        # A trava no pedido faz o segundo clique esperar o primeiro terminar, para não nascerem duas etiquetas.
        order = db.session.get(Order, order_id, with_for_update=True, populate_existing=True)
        try:
            if order.label_id and order.label_status != "cancelled":
                raise LabelError("Este pedido já tem etiqueta.")
            if order.status != OrderStatus.PAID:
                raise LabelError("A etiqueta só pode ser feita em pedido pago e ainda não enviado.")
            if not self.tem_dados(order):
                raise LabelError("Este pedido não tem os dados da etiqueta. Faça direto na SuperFrete e cole o código aqui.")
            if self.is_demo:
                novo = f"demo-{order.id}"
            else:
                dados = self._pedir("/api/v0/cart", self._envio(order))
                novo = str(dados.get("id") or "")
                if not re.fullmatch(r"[\w-]{1,64}", novo):
                    raise LabelError(FALHOU)
            order.label_id, order.label_status, order.tracking_code = novo, "pending", None
            db.session.commit()
            return order
        finally:
            db.session.rollback()  # solta a trava quando algo falhou; depois do commit não faz nada

    def atualizar(self, order: Order) -> None:
        """Pergunta à SuperFrete como está a etiqueta e traz o rastreio."""
        if not order.label_id:
            raise LabelError("Este pedido ainda não tem etiqueta.")
        if self.is_demo:
            dados = {"status": "released", "tracking": f"DEMO{order.id:06d}BR"}
        else:
            dados = self._pedir("/api/v0/order/info/" + quote(order.label_id, safe=""))
        situacao = {"canceled": "cancelled"}.get(dados.get("status"), dados.get("status"))
        if situacao not in SITUACOES:
            raise LabelError(FALHOU)
        antes = (order.status, order.tracking_code)  # [back-25-emails]
        order.label_status = situacao
        if dados.get("tracking"):
            order.tracking_code = str(dados["tracking"])[:40]
        # A situação do pedido só anda para a frente, e pedido cancelado ou não pago não muda sozinho.
        if situacao == "posted" and order.status == OrderStatus.PAID:
            order.status = OrderStatus.SHIPPED
        elif situacao == "delivered" and order.status in (OrderStatus.PAID, OrderStatus.SHIPPED):
            order.status = OrderStatus.DELIVERED
        db.session.commit()
        self._avisar_envio(order, antes)  # [back-25-emails]

    def link_impressao(self, order: Order) -> str:
        if not order.label_id or order.label_status in ("pending", "cancelled"):
            raise LabelError("A etiqueta só pode ser impressa depois de paga.")
        url = str(self._pedir("/api/v0/tag/print", {"orders": [order.label_id]}).get("url") or "")
        partes = urlparse(url)
        # Só abre endereço da própria SuperFrete.
        if partes.scheme != "https" or not (partes.hostname or "").endswith(".superfrete.com"):
            raise LabelError(FALHOU)
        return url

    def salvar_rastreio(self, order: Order, codigo: str) -> bool:  # [back-25-emails] antes não devolvia nada. Agora: se a cliente foi avisada
        """Para etiqueta feita direto na SuperFrete ou nos Correios."""
        codigo = re.sub(r"\s", "", codigo or "").upper()
        if codigo and not re.fullmatch(r"[A-Z0-9-]{6,40}", codigo):
            raise LabelError("Confira o código de rastreio: ele tem só letras e números.")
        antes = (order.status, order.tracking_code)  # [back-25-emails]
        order.tracking_code = codigo or None
        db.session.commit()
        return self._avisar_envio(order, antes)  # [back-25-emails]

    # [back-25-emails] novo: avisa a cliente quando o pacote sai, ou quando o código chega (ou é corrigido) depois
    @staticmethod
    def _avisar_envio(order: Order, antes: tuple) -> bool:
        if order.status != OrderStatus.SHIPPED or (order.status, order.tracking_code) == antes:
            return False
        if antes[0] == OrderStatus.SHIPPED and not order.tracking_code:
            return False  # o código foi apagado: nada a contar
        return EmailService().pedido_enviado(order)

    # ---------- Aviso automático (webhook) ----------
    def receber_aviso(self, corpo: bytes, assinatura: str) -> bool:
        """Devolve False se o aviso não veio mesmo da SuperFrete."""
        segredo = self.config["SUPERFRETE_WEBHOOK_SECRET"]
        certa = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
        if not segredo or not hmac.compare_digest(certa.encode(), (assinatura or "").strip().lower().encode()):
            return False
        try:
            label_id = str(json.loads(corpo)["data"]["id"])
        except (ValueError, KeyError, TypeError):
            return True  # assinado, mas sem etiqueta dentro: nada a fazer
        order = Order.query.filter_by(label_id=label_id).first()
        if order:  # em vez de confiar no aviso, pergunta a situação atual (avisos podem chegar fora de ordem)
            self.atualizar(order)
        return True

    def ligar_avisos(self) -> str:
        """Cadastra o endereço do site na SuperFrete e devolve o segredo que vai no servidor."""
        dados = self._pedir("/api/v0/webhook", {
            "name": "Site " + self.config["LOJA"]["nome"], "url": self.config["BASE_URL"].rstrip("/") + "/envios/webhook",
            "events": ["order.generated", "order.posted", "order.delivered", "order.cancelled"]})
        if not dados.get("secret_token"):
            raise LabelError(FALHOU)
        return dados["secret_token"]

    # ---------- Conversa com a SuperFrete ----------
    def remetente_faltando(self) -> list[str]:
        return [var for _, var, obrigatorio, _ in REMETENTE if obrigatorio and not self.config[var]]

    def _envio(self, order: Order) -> dict:
        """Documentação: https://superfrete.readme.io/reference/adicionar-frete-carrinho"""
        if self.remetente_faltando():
            current_app.logger.error("Etiqueta: falta %s no ambiente.", ", ".join(self.remetente_faltando()))
            raise LabelError("Falta configurar o endereço de quem envia. Avise a Vale Tec.")
        de = {campo: self.config[var].strip()[:limite] for campo, var, _, limite in REMETENTE}
        for campo in ("postal_code", "document"):
            de[campo] = re.sub(r"\D", "", de[campo])
        if not de["document"]:
            del de["document"]  # sem ele, a SuperFrete usa o CPF ou CNPJ da conta
        return {
            "from": de,
            "to": {**order.ship_to, "name": order.customer_name[:50], "document": order.customer_cpf,
                   "phone": order.customer_phone or "", "email": order.customer_email},
            "service": int(order.shipping_service_id),
            "products": [{"name": i.product_name, "quantity": i.quantity, "unitary_value": i.unit_price_cents / 100}
                         for i in order.items],
            "volumes": order.shipping_box,
            # non_commercial: vai com declaração de conteúdo. Se a Patricia emitir nota fiscal, isto muda.
            "options": {"insurance_value": None, "receipt": False, "own_hand": False, "non_commercial": True,
                        "tags": [{"tag": str(order.id), "url": self.config["BASE_URL"]}]},
            "platform": self.config["LOJA"]["nome"]}

    def _pedir(self, caminho: str, dados: dict | None = None) -> dict:
        if not self.config["SUPERFRETE_TOKEN"]:
            raise LabelError("Falta ligar a conta da SuperFrete. Avise a Vale Tec.")
        try:
            resposta = self.superfrete._chamar(caminho, dados)
        except (OSError, ValueError) as erro:
            # O registro leva só o código do erro: a resposta pode repetir CPF e endereço.
            codigo = getattr(erro, "code", None)
            current_app.logger.error("Etiqueta: a SuperFrete falhou em %s (%s).", caminho.split("/")[3], codigo or type(erro).__name__)
            if codigo and 400 <= codigo < 500:
                raise LabelError("A SuperFrete recusou o pedido. Confira os dados da entrega ou faça a etiqueta por lá.") from erro
            raise LabelError(FALHOU) from erro
        if not isinstance(resposta, dict):
            raise LabelError(FALHOU)
        return resposta
