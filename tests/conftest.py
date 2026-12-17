import pytest

from app import create_app
from app.extensions import db as _db
from app.models import Product, User


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        _db.session.add(Product(name="Vaso Azul", slug="vaso-azul", price_cents=8900, stock=3))
        admin = User(name="Admin", email="admin@teste.com", is_admin=True)
        admin.set_password("senha12345")
        _db.session.add(admin)
        _db.session.commit()
        yield app
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
