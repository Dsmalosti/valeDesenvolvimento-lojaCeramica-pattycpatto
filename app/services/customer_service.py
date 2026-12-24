# [back-29-apagar-dados-da-cliente] Arquivo novo: as clientes da loja e o pedido de exclusão de dados (LGPD, art. 18).
# Os dados ficam em dois lugares: na conta (users) e copiados em cada pedido (orders). Quem compra sem conta só existe no pedido.
# Apagar troca os dados pessoais por um aviso e mantém peças, valores, data e situação: os números de "Vendas" não mudam.
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from flask import current_app
from sqlalchemy import func, null

from ..extensions import db
from ..models import Order, OrderStatus, User
from .payment_service import PaymentService

NOME_APAGADO = "Dados apagados"
ENDERECO_APAGADO = "Endereço apagado a pedido da cliente."
DO_PAGAMENTO = ("preferencia", "pagamentos")  # o que fica do pagamento: números e valores, sem dado pessoal
DIAS_GARANTIA = 120  # 90 dias da lei, mais a entrega


class CustomerError(Exception):
    """Mensagem já pronta para mostrar à Patricia."""


@dataclass
class Cliente:
    conta: User | None    # None = comprou sem criar conta
    email: str
    pedidos: list[Order]
    de_outra_conta: list[Order]  # pedidos com este e-mail, mas feitos por outra conta: não são apagados junto

    @property
    def nome(self) -> str:
        return self.conta.name if self.conta else self.pedidos[0].customer_name


class CustomerService:
    # ---------- Encontrar ----------
    def listar(self) -> list[dict]:
        """Uma linha por pessoa: contas e quem comprou sem conta (reconhecida pelo e-mail). A conta do painel fica fora."""
        contas = {u.id: u for u in User.query.filter_by(is_admin=False)}
        por_email = {u.email.lower(): u.id for u in contas.values()}
        linhas = {("conta", u.id): {"nome": u.name, "email": u.email, "conta": u.id, "pedido": None, "pedidos": 0}
                  for u in contas.values()}
        for o in Order.query.filter(Order.customer_email != "").order_by(Order.id.desc()):
            email = o.customer_email.lower()
            dona = o.user_id if o.user_id in contas else por_email.get(email)
            chave = ("conta", dona) if dona else ("email", email)
            linha = linhas.setdefault(chave, {"nome": o.customer_name, "email": o.customer_email, "conta": None,
                                              "pedido": o.id, "pedidos": 0})
            linha["pedidos"] += 1
        return sorted(linhas.values(), key=lambda c: c["nome"].lower())

    def buscar(self, user_id: int | None = None, order_id: int | None = None, travar: bool = False) -> Cliente | None:
        if order_id:
            order = db.session.get(Order, order_id)
            if order is None or not order.customer_email:  # não existe, ou já foi apagado
                return None
            email = order.customer_email.lower()
            # Venda que a Patricia lançou logada no painel é da cliente do pedido, não da conta do painel.
            conta = order.user if order.user and not order.user.is_admin else None
            conta = conta or User.query.filter(func.lower(User.email) == email, User.is_admin.is_(False)).first()
        else:
            conta = User.query.filter_by(id=user_id, is_admin=False).first()
            if conta is None:
                return None
        if conta:
            email = conta.email.lower()
            if travar:  # ninguém faz um pedido novo com esta conta enquanto ela é apagada
                conta = db.session.get(User, conta.id, with_for_update=True, populate_existing=True)
                if conta is None:
                    return None

        sem_dona = db.or_(Order.user_id.is_(None), Order.user_id.in_(db.select(User.id).where(User.is_admin.is_(True))))
        mesmo_email = func.lower(Order.customer_email) == email
        dela = db.and_(mesmo_email, sem_dona)
        if conta:
            dela = db.or_(Order.user_id == conta.id, dela)
        pedidos = Order.query.filter(dela).order_by(Order.id.desc())
        if travar:
            pedidos = pedidos.with_for_update().populate_existing()
        pedidos = pedidos.all()
        ids = [o.id for o in pedidos]
        outros = Order.query.filter(mesmo_email, Order.id.notin_(ids)).order_by(Order.id).all()
        return Cliente(conta, email, pedidos, outros) if conta or pedidos else None

    # ---------- Pode apagar? ----------
    def impedimentos(self, cliente: Cliente) -> list[str]:
        """O que precisa terminar antes. Vazio = pode apagar."""
        textos = []
        for o in cliente.pedidos:
            if o.status in (OrderStatus.PAID, OrderStatus.SHIPPED):
                textos.append(f"O pedido {o.id} está em andamento. Espere a entrega e marque como Entregue, ou cancele.")
            elif self._ainda_pode_pagar(o):
                textos.append(f"O pedido {o.id} ainda pode ser pago. Tente de novo mais tarde.")
            elif PaymentService.avisos(o):
                textos.append(f"O pedido {o.id} tem um aviso de pagamento. Resolva o aviso antes.")
        return textos

    @staticmethod
    def _ainda_pode_pagar(order: Order) -> bool:
        if order.status != OrderStatus.PENDING:
            return False
        minutos = current_app.config["MINUTOS_PARA_PAGAR"]
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        dados = [p.raw_response or {} for p in order.payments]
        return (order.created_at > agora - timedelta(minutes=minutos)
                or any(d.get("vence", 0) > time.time() for d in dados)
                or any(p.get("original") == "in_process" for d in dados for p in (d.get("pagamentos") or {}).values()))

    @staticmethod
    def na_garantia(cliente: Cliente) -> list[int]:
        desde = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=DIAS_GARANTIA)
        return [o.id for o in cliente.pedidos if o.status == OrderStatus.DELIVERED and o.created_at >= desde]

    # ---------- Apagar ----------
    def apagar(self, user_id: int | None = None, order_id: int | None = None) -> None:
        """Não tem volta. Confere tudo de novo com o banco travado: algo pode ter mudado desde que a tela abriu."""
        try:
            cliente = self.buscar(user_id, order_id, travar=True)
            if cliente is None:
                raise CustomerError("Os dados desta cliente já foram apagados.")
            impedimentos = self.impedimentos(cliente)
            if impedimentos:
                raise CustomerError(impedimentos[0])
            for order in cliente.pedidos:
                self._limpar(order)
            if cliente.conta:
                db.session.flush()  # solta os pedidos da conta antes de apagar
                db.session.delete(cliente.conta)
            db.session.commit()
        finally:
            db.session.rollback()  # solta as travas quando algo falhou; depois do commit não faz nada

    @staticmethod
    def _limpar(order: Order) -> None:
        order.user = None
        order.customer_name, order.customer_email, order.shipping_address = NOME_APAGADO, "", ENDERECO_APAGADO
        order.customer_cpf = order.customer_phone = None
        order.ship_to = null()  # null() grava vazio de verdade; None gravaria a palavra "null" na coluna
        # O código de rastreio e o número da etiqueta levam ao nome e ao endereço na SuperFrete e nos Correios.
        order.label_id = order.label_status = order.tracking_code = None
        if order.status == OrderStatus.PENDING:
            order.status = OrderStatus.CANCELLED  # nunca foi pago, e não há mais para quem cobrar
        for p in order.payments:
            p.raw_response = {k: v for k, v in (p.raw_response or {}).items() if k in DO_PAGAMENTO}
