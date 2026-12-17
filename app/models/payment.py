import enum
from datetime import datetime, timezone

from ..extensions import db


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REFUNDED = "refunded"


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    provider = db.Column(db.String(30), nullable=False)          # "mercadopago", "fake"...
    external_id = db.Column(db.String(120), index=True)          # id da preferência/pagamento no gateway
    status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    amount_cents = db.Column(db.Integer, nullable=False)
    raw_response = db.Column(db.JSON)                            # último payload recebido (auditoria)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    order = db.relationship("Order", back_populates="payments")
