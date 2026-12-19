from datetime import datetime, timezone

from ..extensions import db


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)

    products = db.relationship("Product", back_populates="category")


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(150), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default="")
    # Valores em centavos para evitar erros de arredondamento.
    price_cents = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=0, nullable=False)
    # [back-03-fotos-e-medidas] "image" continua existindo e agora guarda a CAPA da peça
    # (a primeira foto da galeria). Antes era a única foto. As outras ficam em ProductImage.
    image = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    # [back-03-fotos-e-medidas] novo: peso e medidas da peça JÁ EMBALADA, para o frete.
    # Opcionais (peça antiga fica sem). Gramas e centímetros inteiros, como a SuperFrete pede.
    weight_g = db.Column(db.Integer)
    height_cm = db.Column(db.Integer)
    width_cm = db.Column(db.Integer)
    length_cm = db.Column(db.Integer)

    category = db.relationship("Category", back_populates="products")
    # [back-03-fotos-e-medidas] novo: galeria de fotos, na ordem em que aparecem na loja.
    images = db.relationship("ProductImage", back_populates="product", order_by="ProductImage.position",
                             cascade="all, delete-orphan")
    # [back-12-promocoes] novo. "selectin" busca as promoções da lista inteira de uma vez, em vez de uma
    # consulta por peça.
    promotions = db.relationship("Promotion", secondary="promotion_products", back_populates="products",
                                 lazy="selectin")

    # [back-12-promocoes] novo: a promoção que vale hoje. Em duas ao mesmo tempo, vale o maior desconto
    # (não somam).
    @property
    def promo(self):
        no_ar = [p for p in self.promotions if p.status == "no-ar"]
        return max(no_ar, key=lambda p: (p.percent, p.id), default=None)

    # [back-12-promocoes] novo: o preço que a cliente paga. price_cents continua sendo o preço cheio.
    @property
    def final_cents(self) -> int:
        promo = self.promo
        if promo is None:
            return self.price_cents
        return (self.price_cents * (100 - promo.percent) + 50) // 100  # arredonda para o centavo mais perto

    @property
    def price(self) -> float:
        return self.price_cents / 100

    # [back-03-fotos-e-medidas] novo: nomes dos arquivos na ordem da galeria. Peça antiga, que só
    # tem "image", devolve a lista com ela; peça sem foto devolve lista vazia.
    @property
    def photos(self) -> list[str]:
        if self.images:
            return [i.filename for i in self.images]
        return [self.image] if self.image else []


# [back-03-fotos-e-medidas] nova tabela: uma linha por foto da peça.
class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    position = db.Column(db.Integer, default=0, nullable=False)  # 0 = capa
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    product = db.relationship("Product", back_populates="images")
