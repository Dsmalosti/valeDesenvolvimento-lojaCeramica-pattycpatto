"""[back-30-correcoes-do-scan] As falhas achadas pelo Claude Security em 24/12/2026. Cada teste repete um ataque."""
import pytest
from sqlalchemy import event

from app import create_app
from app.extensions import db
from app.models import Order, Product
from app.services import shipping_service
from app.utils import limites
from config import ProductionConfig
from tests.test_frete import BOM
from tests.test_pagamento import comprar, mp  # noqa: F401  (mp é o Mercado Pago de mentira)


def cpf(n: int) -> str:
    """Um CPF inventado, com os dois últimos números certos."""
    d = f"{n:09d}"
    for tam in (9, 10):
        d += str(sum(int(x) * p for x, p in zip(d, range(tam + 1, 1, -1))) * 10 % 11 % 10)
    return d


def estoque(quantos):
    db.session.get(Product, 1).stock = quantos
    db.session.commit()


def fechar(c, quantidade=1, **mais):
    """Do botão "Pôr na sacola" até o pedido criado."""
    c.post("/carrinho/adicionar/1", data={"quantity": quantidade})
    c.post("/checkout/frete", data={"cep": "01310-100"})
    return c.post("/checkout/", data={**BOM, **mais})


# ---------- F9: sacola cheia de peças que não existem ----------
def test_sacola_so_aceita_peca_da_loja(client):
    assert client.post("/carrinho/adicionar/777").status_code == 404
    db.session.get(Product, 1).is_active = False
    db.session.commit()
    assert client.post("/carrinho/adicionar/1").status_code == 404
    client.post("/carrinho/atualizar/888", data={"quantity": 1})
    with client.session_transaction() as s:
        assert not s.get("cart")


def test_sacola_inventada_nao_sobrecarrega_o_banco(client, app):
    with client.session_transaction() as s:
        s["cart"] = {str(n): 1 for n in range(1, 400)}
    consultas = []
    event.listen(db.engine, "before_cursor_execute", lambda *a: consultas.append(a[2]))
    assert "Vaso Azul" in client.get("/carrinho/").get_data(as_text=True)
    assert len(consultas) < 15


def test_sacola_tem_limite_de_pecas_diferentes(client):
    db.session.add_all([Product(name=f"Peça {n}", slug=f"peca-{n}", price_cents=1000, stock=5) for n in range(35)])
    db.session.commit()
    for n in range(1, 33):
        r = client.post(f"/carrinho/adicionar/{n}", follow_redirects=True)
    assert "30 peças diferentes" in r.get_data(as_text=True)
    with client.session_transaction() as s:
        assert len(s["cart"]) == 30
