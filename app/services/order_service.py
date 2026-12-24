from datetime import datetime, timedelta, timezone  # [back-24-pagamento-real]

from flask import current_app  # [back-24-pagamento-real]
from sqlalchemy import func, or_  # [back-24-pagamento-real]  [back-30] + or_

from ..extensions import db
from ..models import Order, OrderItem, OrderStatus, Product  # [back-24-pagamento-real] + Product
from .email_service import EmailService  # [back-25-emails]

# [back-24-pagamento-real] novo: nestas situações a peça já saiu do estoque
VENDIDO = (OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.DELIVERED)


class OutOfStockError(Exception):
    pass


# [back-30-correcoes-do-scan] novo: cada pedido sem pagar guarda peças. Sem limite, uma pessoa só deixava a loja "esgotada".
MAXIMO_SEM_PAGAR = 3


class MuitosPedidosError(Exception):
    pass


class OrderService:
    def create_from_cart(self, cart_items: list[dict], customer: dict, user=None,
                         shipping: dict | None = None, meus: list[int] = ()) -> Order:  # [back-24-pagamento-real] + meus (pedidos desta mesma pessoa)   # [back-17-frete-e-dados-de-entrega] + shipping (opção do ShippingService)
        if not cart_items:
            raise ValueError("Carrinho vazio.")

        order = Order(
            user=user,
            customer_name=customer["name"],
            customer_email=customer["email"],
            shipping_address=customer["address"],
            # [back-17-frete-e-dados-de-entrega] novo
            customer_cpf=customer.get("cpf"), customer_phone=customer.get("phone"),
            shipping_service=shipping["name"] if shipping else None,
            shipping_days=shipping["days"] if shipping else None,
            shipping_cents=shipping["cents"] if shipping else 0,
            # [back-23-etiqueta-no-painel] novo: dados para a etiqueta
            ship_to=customer.get("ship_to"), shipping_service_id=shipping["id"] if shipping else None,
            shipping_box=shipping.get("box") if shipping else None,
            status=OrderStatus.PENDING,
        )
        total = 0
        self.conferir_estoque([(i["product"], i["quantity"]) for i in cart_items], meus)  # [back-24-pagamento-real] antes: a conta era feita aqui, sem olhar quem está pagando
        self._conferir_sem_pagar(customer.get("cpf"), meus)  # [back-30-correcoes-do-scan] novo
        for item in cart_items:
            product, qty = item["product"], item["quantity"]
            order.items.append(OrderItem(
                product=product, product_name=product.name,
                unit_price_cents=product.final_cents, quantity=qty,  # [back-12-promocoes] antes: price_cents (preço cheio)
            ))
            total += product.final_cents * qty  # [back-12-promocoes] antes: price_cents (preço cheio)
        order.total_cents = total + order.shipping_cents  # [back-17-frete-e-dados-de-entrega] antes: total (só as peças)
        db.session.add(order)
        db.session.commit()
        return order

    def mark_paid(self, order: Order) -> None:
        """Chamado quando o gateway confirma o pagamento. Baixa o estoque uma única vez."""
        # [back-25-emails] antes só mudava a situação. Os e-mails saem uma vez, na hora em que o pedido vira "pago".
        if self._mudar(order, OrderStatus.PAID, so_de=(OrderStatus.PENDING,)):
            EmailService().pedido_pago(order)
            EmailService().nova_venda(order)

    # [back-24-pagamento-real] novo: o dinheiro voltou. Se a peça ainda não saiu, o pedido é cancelado e ela volta para a loja.
    def mark_refunded(self, order: Order) -> None:
        self._mudar(order, OrderStatus.CANCELLED, so_de=(OrderStatus.PENDING, OrderStatus.PAID))

    # [back-24-pagamento-real] novo: com a trava, dois avisos ao mesmo tempo não baixam o estoque duas vezes.
    def _mudar(self, order: Order, novo: OrderStatus, so_de=tuple(OrderStatus)) -> OrderStatus | None:  # [back-25-emails] antes não devolvia nada. Agora: a situação anterior, se mudou
        order = db.session.get(Order, order.id, with_for_update=True, populate_existing=True)
        antes = order.status  # [back-25-emails]
        if order.status in so_de:
            # Pode ficar abaixo de zero se a peça foi vendida a mais: o painel avisa a Patricia.
            sentido = (order.status in VENDIDO) - (novo in VENDIDO)  # -1 sai do estoque, +1 volta
            for item in sorted(order.items, key=lambda i: i.product_id):
                if sentido:
                    item.product.stock = Product.stock + sentido * item.quantity
            order.status = novo
        db.session.commit()
        return antes if antes in so_de and antes != novo else None  # [back-25-emails]

    # [back-30-correcoes-do-scan] novos
    @staticmethod
    def _ainda_guardando() -> tuple:
        """Pedidos sem pagar que ainda seguram peças."""
        inicio = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=current_app.config["MINUTOS_PARA_PAGAR"])
        return Order.status == OrderStatus.PENDING, Order.created_at >= inicio

    def _conferir_sem_pagar(self, cpf: str | None, meus: list[int]) -> None:
        """Pelo CPF ou pelo navegador. O e-mail fica de fora: quem soubesse o de outra pessoa conseguiria travar as compras dela."""
        dela = [Order.id.in_(list(meus))] + ([Order.customer_cpf == cpf] if cpf else [])
        if Order.query.filter(*self._ainda_guardando(), or_(*dela)).count() >= MAXIMO_SEM_PAGAR:
            raise MuitosPedidosError(f"Você já tem {MAXIMO_SEM_PAGAR} pedidos esperando pagamento. Pague um deles ou espere até "
                                     f"{current_app.config['MINUTOS_PARA_PAGAR']} minutos. Se precisar, chame a Patricia no WhatsApp.")

    # [back-24-pagamento-real] novo: a peça fica guardada para quem está pagando. Antes, duas pessoas podiam pagar a última.
    def conferir_estoque(self, pecas: list, meus: list[int] = ()) -> None:
        ids = sorted(p.id for p, _ in pecas)
        Product.query.filter(Product.id.in_(ids)).order_by(Product.id).with_for_update().populate_existing().all()
        guardadas = dict(db.session.query(OrderItem.product_id, func.sum(OrderItem.quantity)).join(Order)
                         .filter(*self._ainda_guardando(),  # [back-30-correcoes-do-scan] a mesma conta, agora num lugar só
                                 OrderItem.product_id.in_(ids), Order.id.notin_(list(meus)))
                         .group_by(OrderItem.product_id).all())
        for product, qty in pecas:
            if qty < 1:  # [back-27-seguranca] novo: última barreira contra quantidade negativa, que diminuía o total
                raise OutOfStockError(f"Confira a quantidade de {product.name}.")
            if product.stock < qty:
                raise OutOfStockError(f"Estoque insuficiente para {product.name}.")
            if product.stock - guardadas.get(product.id, 0) < qty:
                raise OutOfStockError(f"{product.name}: outra pessoa está pagando agora. Se ela desistir, a peça volta "
                                      f"em até {current_app.config['MINUTOS_PARA_PAGAR']} minutos.")

    def update_status(self, order: Order, status: OrderStatus) -> bool:  # [back-25-emails] antes não devolvia nada. Agora: se a cliente foi avisada
        antes = self._mudar(order, status)  # [back-24-pagamento-real] antes só trocava a situação. Agora marcar "Pago" baixa o estoque, e cancelar devolve.
        # [back-25-emails] só quando o pedido anda para a frente: corrigir uma situação errada não manda e-mail de novo
        if status == OrderStatus.PAID and antes == OrderStatus.PENDING:
            return EmailService().pedido_pago(order)
        if status == OrderStatus.SHIPPED and antes in (OrderStatus.PENDING, OrderStatus.PAID):
            return EmailService().pedido_enviado(order)
        return False
