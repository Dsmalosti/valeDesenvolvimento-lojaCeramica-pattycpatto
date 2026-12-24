"""[back-29-apagar-dados-da-cliente] A cliente pede, e a Patricia apaga pelo painel."""
from datetime import datetime, timedelta, timezone

import pytest
from flask import g
from sqlalchemy import text

from app.extensions import db
from app.models import Order, OrderItem, OrderStatus, Payment, PaymentStatus, Product, User
from app.services.customer_service import CustomerError, CustomerService
from app.services.email_service import EmailService
from app.services.metrics_service import MetricsService

SENHA = "senha12345"
PESSOAIS = ["Ana Lima", "ana@example.com", "52998224725", "11912345678", "Rua das Flores", "AA123456789BR", "etq-"]


def pedido(status=OrderStatus.DELIVERED, email="ana@example.com", dias=200, user=None, pagamento=PaymentStatus.APPROVED, **mais):
    o = Order(user=user, customer_name="Ana Lima", customer_email=email, shipping_address="Rua das Flores, 10",
              customer_cpf="52998224725", customer_phone="11912345678", ship_to={"address": "Rua das Flores"},
              shipping_service="PAC", shipping_cents=1890, shipping_days=8, total_cents=10790, status=status,
              label_status="delivered", tracking_code="AA123456789BR",
              created_at=datetime.now(timezone.utc) - timedelta(days=dias))
    o.items.append(OrderItem(product=Product.query.first(), product_name="Vaso Azul", unit_price_cents=8900, quantity=1))
    o.payments.append(Payment(provider="mercadopago", external_id="ref", status=pagamento, amount_cents=10790,
                              raw_response=mais.pop("raw", {"preferencia": "p1", "link": "https://mp/ana@example.com",
                                                            "payer": {"email": "ana@example.com"}, "pagamentos": {}})))
    for k, v in mais.items():
        setattr(o, k, v)
    db.session.add(o)
    db.session.flush()
    o.label_id = f"etq-{o.id}"
    db.session.commit()
    return o


@pytest.fixture
def ana(app):
    app.before_request(lambda: [g.pop(x, None) for x in ("_login_user", "nonce")] and None)
    u = User(name="Ana Lima", email="ana@example.com")
    u.set_password(SENHA)
    db.session.add(u)
    db.session.commit()
    return u


def entrar(app, email):
    c = app.test_client()
    assert c.post("/conta/entrar", data={"email": email, "password": SENHA}).status_code == 302
    return c


def banco():
    """Tudo o que está gravado nas tabelas com dados de pessoas, como texto."""
    return " ".join(str(tuple(l)) for t in ("users", "orders", "payments") for l in db.session.execute(text(f"SELECT * FROM {t}")))


# ---------- Apagar ----------
def test_apaga_a_conta_e_os_dados_dos_pedidos(app, ana):
    com_conta, sem_conta = pedido(user=ana).id, pedido(email="Ana@Example.com").id
    CustomerService().apagar(user_id=ana.id)
    gravado = banco()
    assert [p for p in PESSOAIS if p.lower() in gravado.lower()] == []
    assert User.query.filter_by(is_admin=False).count() == 0
    for numero in (com_conta, sem_conta):
        o = db.session.get(Order, numero)
        assert (o.status, o.total_cents, o.shipping_cents, o.items[0].product_name) == (OrderStatus.DELIVERED, 10790, 1890, "Vaso Azul")
        assert o.payments[0].status == PaymentStatus.APPROVED and o.payments[0].amount_cents == 10790
    assert db.session.execute(text("SELECT count(*) FROM orders WHERE ship_to IS NOT NULL")).scalar() == 0


def test_quem_comprou_sem_conta(app):
    a, b, outra = pedido(), pedido(), pedido(email="bia@example.com", customer_name="Bia")
    CustomerService().apagar(order_id=a.id)
    assert b.customer_email == "" and outra.customer_email == "bia@example.com" and outra.customer_cpf


def test_as_vendas_nao_mudam(app):
    for _ in range(2):
        pedido(dias=0)
    antes = MetricsService().resumo()
    assert antes["mes"]["pedidos"] == 2 and antes["voltaram"]
    CustomerService().apagar(order_id=1)
    pedido(dias=0, email="bia@example.com")
    CustomerService().apagar(order_id=3)
    depois = MetricsService().resumo()
    assert depois["mes"]["pedidos"] == 3 and depois["mes"]["total_cents"] == 3 * 8900
    assert depois["voltaram"] == []  # pedidos apagados não viram "uma cliente que voltou"


def test_a_conta_aberta_em_outro_aparelho_cai(app, ana):
    c = entrar(app, ana.email)
    assert c.get("/conta/").status_code == 200
    CustomerService().apagar(user_id=ana.id)
    assert c.get("/conta/").status_code == 302


def test_pedido_antigo_sem_pagar_e_cancelado(app):
    o = pedido(OrderStatus.PENDING, pagamento=PaymentStatus.PENDING)
    estoque = Product.query.first().stock
    CustomerService().apagar(order_id=o.id)
    assert o.status == OrderStatus.CANCELLED and Product.query.first().stock == estoque


# ---------- Quando não pode ----------
@pytest.mark.parametrize("dados", [
    {"status": OrderStatus.PAID}, {"status": OrderStatus.SHIPPED},
    {"status": OrderStatus.PENDING, "pagamento": PaymentStatus.PENDING, "dias": 0},
    {"status": OrderStatus.PENDING, "pagamento": PaymentStatus.PENDING, "raw": {"vence": 99999999999}},
    {"status": OrderStatus.PENDING, "pagamento": PaymentStatus.PENDING,
     "raw": {"pagamentos": {"1": {"situacao": "pending", "original": "in_process", "centavos": 10790, "moeda": "BRL"}}}},
    {"status": OrderStatus.CANCELLED},  # pagou e foi cancelado: falta devolver o dinheiro
])
def test_pedido_em_andamento_trava(app, ana, dados):
    pedido(user=ana)
    preso = pedido(user=ana, **dados)
    with pytest.raises(CustomerError, match=f"pedido {preso.id}"):
        CustomerService().apagar(user_id=ana.id)
    assert User.query.filter_by(email="ana@example.com").one()
    assert all(o.customer_cpf for o in Order.query)  # ou apaga tudo, ou nada


def test_pedido_de_outra_conta_com_o_mesmo_email_fica(app, ana):
    bia = User(name="Bia", email="bia@example.com", password_hash="x")
    presente = pedido(user=bia)
    assert [o.id for o in CustomerService().buscar(user_id=ana.id).de_outra_conta] == [presente.id]
    CustomerService().apagar(user_id=ana.id)
    assert presente.customer_email == "ana@example.com" and presente.user is bia


def test_a_conta_do_painel_nunca_e_apagada(app):
    dona = User.query.filter_by(is_admin=True).one()
    assert CustomerService().buscar(user_id=dona.id) is None
    venda = pedido(user=dona)  # a Patricia lançou a venda logada no painel
    teste = pedido(user=dona, email=dona.email)
    CustomerService().apagar(order_id=venda.id)
    CustomerService().apagar(order_id=teste.id)
    assert venda.customer_email == "" and teste.customer_email == "" and User.query.filter_by(is_admin=True).count() == 1


# ---------- Telas ----------
def test_so_o_painel_ve_e_apaga(app, ana):
    o = pedido(user=ana)
    for c in (app.test_client(), entrar(app, ana.email)):
        for rota in ("/admin/clientes", f"/admin/clientes/conta/{ana.id}", f"/admin/clientes/pedido/{o.id}"):
            assert c.get(rota).status_code in (302, 401, 403)
        assert c.post(f"/admin/clientes/conta/{ana.id}", data={"confirmo": "1"}).status_code in (302, 401, 403)
    assert User.query.filter_by(email="ana@example.com").one() and o.customer_cpf


def test_telas_do_painel(app, ana):
    o = pedido(user=ana, dias=10)
    guest = pedido(email="bia@example.com", customer_name="Bia")
    c = entrar(app, "admin@teste.com")
    lista = c.get("/admin/clientes").get_data(as_text=True)
    assert "ana@example.com" in lista and "bia@example.com" in lista and "admin@teste.com" not in lista
    assert f"/admin/clientes/conta/{ana.id}" in lista and f"/admin/clientes/pedido/{guest.id}" in lista
    assert f"/admin/clientes/pedido/{o.id}" in c.get(f"/admin/pedidos/{o.id}").get_data(as_text=True)
    url = f"/admin/clientes/conta/{ana.id}"
    assert "garantia de 90 dias" in c.get(url).get_data(as_text=True)

    r = c.post(url, follow_redirects=True).get_data(as_text=True)  # sem marcar a confirmação
    assert "Nada foi apagado" in r and o.customer_cpf
    r = c.post(url, data={"confirmo": "1"}, follow_redirects=True).get_data(as_text=True)
    assert "Dados apagados" in r and "ana@example.com" not in r
    assert c.get(url).status_code == 404 and c.get(f"/admin/clientes/pedido/{o.id}").status_code == 404
    assert c.post(url, data={"confirmo": "1"}).status_code == 302  # clicou duas vezes
    ficha = c.get(f"/admin/pedidos/{o.id}").get_data(as_text=True)
    assert "Dados apagados" in ficha and "mailto:" not in ficha and "Vaso Azul" in ficha


def test_tela_mostra_o_que_trava(app, ana):
    pedido(OrderStatus.PAID, user=ana)
    tela = entrar(app, "admin@teste.com").get(f"/admin/clientes/conta/{ana.id}").get_data(as_text=True)
    assert "Ainda não dá para apagar" in tela and "Segure para apagar" not in tela


def test_nenhum_email_sai_para_pedido_apagado(app):
    o = pedido()
    CustomerService().apagar(order_id=o.id)
    app.extensions["emails"] = []
    assert EmailService().pedido_enviado(o) is False and app.extensions["emails"] == []
