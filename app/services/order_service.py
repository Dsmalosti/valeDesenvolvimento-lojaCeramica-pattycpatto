from ..extensions import db
from ..models import Order, OrderItem, OrderStatus


class OutOfStockError(Exception):
    pass


class OrderService:
    def create_from_cart(self, cart_items: list[dict], customer: dict, user=None,
                         shipping: dict | None = None) -> Order:  # [back-17-frete-e-dados-de-entrega] + shipping (opção do ShippingService)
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
        for item in cart_items:
            product, qty = item["product"], item["quantity"]
            if product.stock < qty:
                raise OutOfStockError(f"Estoque insuficiente para {product.name}.")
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
        if order.status != OrderStatus.PENDING:
            return
        for item in order.items:
            item.product.stock -= item.quantity
        order.status = OrderStatus.PAID
        db.session.commit()

    def update_status(self, order: Order, status: OrderStatus) -> None:
        order.status = status
        db.session.commit()
