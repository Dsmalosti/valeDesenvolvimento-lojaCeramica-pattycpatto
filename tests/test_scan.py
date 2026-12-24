"""[back-30-correcoes-do-scan] As falhas achadas pelo Claude Security em 24/12/2026. Cada teste repete um ataque."""
from datetime import timedelta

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


# ---------- F1: segurar o estoque com pedidos que ninguém paga ----------
def test_no_maximo_5_de_cada_peca(client):
    estoque(50)
    html = client.post("/carrinho/adicionar/1", data={"quantity": 99}, follow_redirects=True).get_data(as_text=True)
    assert "até 5 unidades de cada peça" in html and 'max="5"' in html
    client.post("/carrinho/atualizar/1", data={"quantity": 40})
    fechar(client, 3)
    assert Order.query.one().items[0].quantity == 5


def test_sacola_antiga_com_muitas_unidades(client):
    estoque(50)
    with client.session_transaction() as s:
        s["cart"] = {"1": 99}
    client.post("/checkout/frete", data={"cep": "01310-100"})
    client.post("/checkout/", data=BOM)
    assert Order.query.one().items[0].quantity == 5


def test_a_pagina_da_peca_nao_oferece_mais_que_o_estoque_nem_que_5(client):
    assert 'max="3"' in client.get("/produto/vaso-azul").get_data(as_text=True)
    estoque(50)
    assert 'max="5"' in client.get("/produto/vaso-azul").get_data(as_text=True)


def test_mesma_pessoa_so_tem_3_pedidos_sem_pagar(client, app):
    estoque(50)
    for _ in range(3):
        fechar(client)
    r = fechar(client, cpf=cpf(1))  # mesmo navegador, outro CPF
    assert r.location == "/carrinho/" and Order.query.count() == 3
    assert "3 pedidos esperando pagamento" in client.get("/carrinho/").get_data(as_text=True)
    assert fechar(app.test_client()).location == "/carrinho/"  # outro navegador, mesmo CPF
    assert Order.query.count() == 3
    fechar(app.test_client(), cpf=cpf(2))  # outra pessoa compra normalmente
    assert Order.query.count() == 4


def test_pedido_pago_ou_vencido_libera_a_vaga(client):
    from app.services.order_service import OrderService
    estoque(50)
    for _ in range(3):
        fechar(client)
    OrderService().mark_paid(db.session.get(Order, 1))
    fechar(client)
    assert Order.query.count() == 4
    db.session.get(Order, 2).created_at -= timedelta(hours=2)
    db.session.commit()
    fechar(client)
    assert Order.query.count() == 5


def test_um_endereco_nao_segura_a_loja_inteira(app):
    estoque(500)
    codigos = [fechar(app.test_client(), 5, cpf=cpf(n)).status_code for n in range(1, 8)]
    assert codigos == [302] * 6 + [429]  # 30 unidades por hora
    outro = app.test_client()
    outro.environ_base["REMOTE_ADDR"] = "10.0.0.9"
    assert fechar(outro, 5, cpf=cpf(99)).status_code == 302


# ---------- F4: gastar a cota da SuperFrete ----------
def test_fechamento_com_erro_tambem_conta_no_limite_do_frete(client, monkeypatch):
    chamadas = []
    original = shipping_service.ShippingService._fake
    monkeypatch.setattr(shipping_service.ShippingService, "_fake", lambda s, cep: chamadas.append(cep) or original(s, cep))
    client.post("/carrinho/adicionar/1")
    for n in range(70):
        r = client.post("/checkout/", data={"cep": f"{1310000 + n:08d}", "name": "Ana Lima"})
    html = r.get_data(as_text=True)
    assert len(chamadas) == 60
    assert r.status_code == 200 and "Muitos cálculos de entrega" in html and "Ana Lima" in html  # não perde o que digitou


# ---------- F6: gastar a cota do Mercado Pago ----------
def test_cookie_antigo_nao_repete_a_consulta(client, mp, monkeypatch):
    comprar(client)
    with client.session_transaction() as s:
        antiga = dict(s)
    for _ in range(5):
        with client.session_transaction() as s:
            s.clear()
            s.update(antiga)
        assert client.get("/checkout/pedido/1").status_code == 200
    assert mp.buscas == 1
    agora = limites.time.time()
    monkeypatch.setattr(limites.time, "time", lambda: agora + 21)
    client.get("/checkout/pedido/1")
    assert mp.buscas == 2


def test_tentar_pagar_de_novo_tem_limite(client, mp):
    comprar(client)
    assert [client.post("/checkout/pedido/1/pagar").status_code for _ in range(11)] == [302] * 10 + [429]


# ---------- F8: e-mail que põe outra pessoa em cópia ----------
def test_link_de_email_nao_aceita_copia_escondida(client):
    fechar(client, email="a?bcc=x%40evil@example.com")
    assert Order.query.one().customer_email == "a?bcc=x%40evil@example.com"
    Order.query.one().created_at -= timedelta(days=2)  # a lista "não pagaram" só mostra depois de algumas horas
    db.session.commit()
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    for tela in ("/admin/pedidos/1", "/admin/vendas"):
        html = client.get(tela).get_data(as_text=True)
        assert "mailto:a?" not in html and 'href="mailto:a%3Fbcc%3Dx%2540evil@example.com"' in html


def test_link_de_email_comum_continua_igual(app):
    assert app.jinja_env.filters["mailto"]("ana.lima@example.com") == "mailto:ana.lima@example.com"
    assert app.jinja_env.filters["mailto"]("ana+loja@example.com") == "mailto:ana%2Bloja@example.com"


# ---------- F5 e F7: limites que se desligavam sozinhos ----------
def test_site_de_verdade_nao_sobe_sem_a_proxies(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "chave-so-do-teste")
    monkeypatch.setattr(ProductionConfig, "PROXIES", 0)
    with pytest.raises(RuntimeError, match="PROXIES"):
        create_app("production")
    monkeypatch.setattr(ProductionConfig, "PROXIES", 1)
    app = create_app("production")
    with app.test_request_context(environ_base={"REMOTE_ADDR": "10.0.0.1"}):
        assert limites.ip() == "10.0.0.1"
