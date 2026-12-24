import hashlib  # [back-27-seguranca]
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from ..extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    orders = db.relationship("Order", back_populates="user")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    # [back-27-seguranca] novos: a sessão leva um pedaço da senha embaralhada. Trocou a senha, os outros aparelhos saem da conta.
    # Antes a sessão guardava só o número da conta e continuava valendo. Não muda o banco.
    @property
    def marca_da_senha(self) -> str:
        return hashlib.sha256(self.password_hash.encode()).hexdigest()[:20]

    def get_id(self) -> str:
        return f"{self.id}.{self.marca_da_senha}"


@login_manager.user_loader
def load_user(user_id):
    # [back-27-seguranca] antes: db.session.get(User, int(user_id))
    numero, _, marca = user_id.partition(".")
    user = db.session.get(User, int(numero)) if numero.isdigit() else None
    return user if user and user.marca_da_senha == marca else None
