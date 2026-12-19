# [back-12-promocoes] Arquivo novo: promoção com nome, desconto, período e as peças que participam.
from datetime import datetime, timezone

from ..extensions import db
from ..utils.datas import hoje

# Quais peças estão em quais promoções. Não guarda preço: ele é calculado na hora (Product.final_cents).
promotion_products = db.Table(
    "promotion_products",
    db.Column("promotion_id", db.Integer, db.ForeignKey("promotions.id", ondelete="CASCADE"), primary_key=True),
    db.Column("product_id", db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class Promotion(db.Model):
    __tablename__ = "promotions"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    percent = db.Column(db.Integer, nullable=False)     # desconto, de 1 a 90
    # Dias no horário de São Paulo. Os dois contam: a promoção vale o último dia inteiro.
    starts_on = db.Column(db.Date, nullable=False)
    ends_on = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    products = db.relationship("Product", secondary=promotion_products, back_populates="promotions")

    @property
    def status(self) -> str:
        """'agendada', 'no-ar' ou 'encerrada'. Vem das datas: ninguém precisa ligar nem desligar."""
        dia = hoje()
        if dia < self.starts_on:
            return "agendada"
        return "no-ar" if dia <= self.ends_on else "encerrada"
