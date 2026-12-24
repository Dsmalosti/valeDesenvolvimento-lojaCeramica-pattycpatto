import enum
from datetime import datetime, timezone

from ..extensions import db


class OrderStatus(str, enum.Enum):
    PENDING = "pending"        # criado, aguardando pagamento
    PAID = "paid"              # pagamento confirmado pelo gateway
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    customer_name = db.Column(db.String(120), nullable=False)
    customer_email = db.Column(db.String(255), nullable=False)
    shipping_address = db.Column(db.Text, nullable=False)
    # [back-17-frete-e-dados-de-entrega] novo: dados que os Correios pedem na declaração de conteúdo (só números) e o frete escolhido.
    # Podem ficar vazios porque os pedidos antigos não têm. O frete é copiado na hora da compra.
    customer_cpf = db.Column(db.String(11))
    customer_phone = db.Column(db.String(11))
    shipping_service = db.Column(db.String(40))  # "PAC", "SEDEX"...
    shipping_days = db.Column(db.Integer)        # prazo máximo informado, em dias úteis
    shipping_cents = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    # [back-23-etiqueta-no-painel] novo: o que a etiqueta da SuperFrete precisa. Vazios nos pedidos antigos.
    ship_to = db.Column(db.JSON)                      # endereço em campos, com os nomes que a SuperFrete usa
    shipping_service_id = db.Column(db.String(10))    # número do serviço (1 PAC, 2 SEDEX)
    shipping_box = db.Column(db.JSON)                 # caixa da cotação: altura, largura, comprimento e peso
    label_id = db.Column(db.String(64), unique=True, index=True)  # número da etiqueta na SuperFrete
    label_status = db.Column(db.String(20))           # pending, released, posted, delivered ou cancelled
    tracking_code = db.Column(db.String(40))          # código de rastreio
    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    total_cents = db.Column(db.Integer, nullable=False, default=0)  # [back-17-frete-e-dados-de-entrega] antes: só as peças; agora peças + frete
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    payments = db.relationship("Payment", back_populates="order")

    # [back-17-frete-e-dados-de-entrega] novo: o valor só das peças
    @property
    def items_cents(self) -> int:
        return self.total_cents - (self.shipping_cents or 0)

    @property
    def total(self) -> float:
        return self.total_cents / 100


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    # Nome e preço copiados no momento da compra (o produto pode mudar depois).
    product_name = db.Column(db.String(150), nullable=False)
    unit_price_cents = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")
