from app.extensions import db
from app.models import Order, OrderStatus, Product


def test_vitrine_lista_produto(client):
    assert "Vaso Azul" in client.get("/").get_data(as_text=True)


def test_compra_com_pagamento_fake_baixa_estoque(client, app):
    client.post("/carrinho/adicionar/1", data={"quantity": 2})
    client.post("/checkout/frete", data={"cep": "11010-000"})  # [back-17-frete-e-dados-de-entrega] calcula a entrega antes
    resp = client.post("/checkout/", data={
        "name": "Maria Souza", "email": "maria@exemplo.com", "cpf": "529.982.247-25", "phone": "(11) 98765-4321", "shipping": "1", "cep": "11010-000", "street": "Rua A", "number": "1", "district": "Centro", "city": "Santos", "state": "SP"})  # [back-16] antes: um campo address
    assert resp.status_code == 302 and "/pagamentos/fake/" in resp.location

    client.post(resp.location)  # aprova no gateway simulado

    with app.app_context():
        order = db.session.get(Order, 1)
        assert order.status == OrderStatus.PAID
        assert db.session.get(Product, 1).stock == 1


def test_painel_exige_admin(client):
    assert client.get("/admin/").status_code == 302
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    assert client.get("/admin/").status_code == 200
