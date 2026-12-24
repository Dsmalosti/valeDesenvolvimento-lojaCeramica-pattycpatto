"""[back-26-area-da-cliente] Meus pedidos, rastreio e quem pode ver o quê."""
from datetime import datetime

import pytest
from flask import g

from app.extensions import db
from app.models import Order, OrderStatus, PaymentStatus, User
from app.utils.filters import data_hora
from tests.test_frete import BOM

SENHA = "senha12345"


@pytest.fixture(autouse=True)
def pessoas(app):
    for nome in ("ana", "bia"):
        u = User(name=f"{nome.title()} Lima", email=f"{nome}@example.com")
        u.set_password(SENHA)
        db.session.add(u)
    db.session.commit()


@pytest.fixture
def novo(app):
    """Outro navegador. O Flask-Login guarda a pessoa em g, que o teste divide entre todos: limpar a cada pedido."""
    app.before_request(lambda: g.pop("_login_user", None) and None)
    return app.test_client


def entrar(c, email="ana@example.com", **mais):
    return c.post("/conta/entrar", data={"email": email, "password": SENHA}, **mais)


def comprar(c, **mais):
    c.post("/carrinho/adicionar/1", data={"quantity": 1})
    c.post("/checkout/frete", data={"cep": "01310-100"})
    c.post("/checkout/", data={**BOM, **mais})
    return Order.query.order_by(Order.id.desc()).first().id


def html(c, url="/conta/"):
    return c.get(url).get_data(as_text=True)


def mudar(numero, status, codigo=None):
    o = db.session.get(Order, numero)
    o.status, o.tracking_code = status, codigo
    db.session.commit()


def test_cada_uma_ve_so_os_seus(novo):
    ana, bia, visita = novo(), novo(), novo()
    entrar(ana), entrar(bia, "bia@example.com")
    n = comprar(ana)
    mudar(n, OrderStatus.SHIPPED, "AA123456789BR")
    assert f"Pedido {n}," in html(ana) and "Vaso Azul" in html(ana) and "Rastrear" in html(ana)
    assert "ainda não fez nenhum pedido" in html(bia)
    r = visita.get("/conta/")
    assert r.status_code == 302 and "/conta/entrar" in r.location
    assert "AA123456789BR" in html(ana, f"/checkout/pedido/{n}")
    for outro in (bia, visita):
        pagina = html(outro, f"/checkout/pedido/{n}")
        assert "AA123456789BR" not in pagina and "Paulista" not in pagina and "Vaso Azul" not in pagina
    assert "Entre na sua conta" in html(visita, f"/checkout/pedido/{n}")


def test_compra_sem_conta_entra_na_conta_so_com_o_mesmo_email(novo):
    ana, bia = novo(), novo()
    n = comprar(ana, email="ANA@example.com")
    outro = comprar(ana, email="outra@example.com")
    entrar(bia, "ana@example.com")
    assert db.session.get(Order, n).user_id is None  # outro navegador: o e-mail sozinho não prova nada
    entrar(ana)
    assert db.session.get(Order, n).user.email == "ana@example.com" and db.session.get(Order, outro).user_id is None


def test_criar_conta_depois_de_comprar(novo):
    c = novo()
    n = comprar(c, email="nova@example.com")
    r = c.post("/conta/cadastro", data={"name": "Nova Lima", "email": "nova@example.com", "password": SENHA})
    assert r.location.endswith("/conta/") and f"Pedido {n}," in html(c)
    r = novo().post("/conta/cadastro", data={"name": "Sem Compra", "email": "sem@example.com", "password": SENHA})
    assert r.location.endswith("/")


def test_sair_fecha_os_pedidos_neste_aparelho(novo):
    c = novo()
    entrar(c)
    n = comprar(c)
    assert "Vaso" not in html(c, f"/checkout/pedido/{n}") and "Total:" in html(c, f"/checkout/pedido/{n}")
    c.post("/conta/sair")
    assert "Total:" not in html(c, f"/checkout/pedido/{n}")
    for url in ("/conta/entrar", f"/checkout/pedido/{n}"):  # o "voltar" do navegador não pode mostrar uma cópia
        assert c.get(url).headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("alvo,vai", [("/checkout/pedido/3", "/checkout/pedido/3"), ("/loja?q=vaso", "/loja?q=vaso"), ("//golpe.com", "/conta/"),
                                      ("/\\golpe.com", "/conta/"), ("https://golpe.com", "/conta/"), ("/\t/golpe.com", "/conta/"), ("", "/conta/")])
def test_depois_de_entrar_volta_para_a_pagina_do_site(novo, alvo, vai):
    assert entrar(novo(), query_string={"next": alvo}).location == vai


def test_patricia_continua_indo_para_o_painel(novo):
    c = novo()
    assert entrar(c, "admin@teste.com").location == "/admin/"
    assert c.get("/conta/").location == "/admin/" and c.get("/conta/entrar").location == "/conta/"
    c = novo()
    r = c.get("/admin/pedidos/1")
    if r.status_code == 302:
        assert entrar(c, "admin@teste.com", query_string={"next": "/admin/pedidos/1"}).location == "/admin/pedidos/1"


def test_segunda_compra_ja_vem_preenchida(novo):
    ana, bia = novo(), novo()
    entrar(ana), entrar(bia, "bia@example.com")
    comprar(ana)
    for c in (ana, bia):
        c.post("/carrinho/adicionar/1", data={"quantity": 1})
    pagina = html(ana, "/checkout/")
    for campo in ("street", "number", "district", "city", "cep"):
        assert f'value="{BOM[campo]}"' in pagina, campo
    assert f'<option selected value="{BOM["state"]}">' in pagina
    assert BOM["street"] not in html(bia, "/checkout/")


@pytest.mark.parametrize("status,codigo,textos", [
    (OrderStatus.SHIPPED, "AA123456789BR", ["a caminho", "data-copiar", "Rastrear nos Correios", "Entrega em"]),
    (OrderStatus.SHIPPED, None, ["O código de rastreio aparece aqui"]),
    (OrderStatus.DELIVERED, "AA123456789BR", ["Pedido entregue", "chegou quebrada"]),
    (OrderStatus.CANCELLED, None, ["Pedido cancelado", "não vai ser enviado"]),
    (OrderStatus.PAID, None, ["Compra aprovada", "Entrega em", "Ver meus pedidos"])])
def test_pagina_em_cada_situacao(novo, status, codigo, textos):
    c = novo()
    entrar(c)
    n = comprar(c)
    mudar(n, status, codigo)
    pagina = html(c, f"/checkout/pedido/{n}")
    assert all(t in pagina for t in textos) and "Vaso Azul" in pagina and c.get("/conta/").status_code == 200


def test_cancelado_com_dinheiro_devolvido(novo):
    c = novo()
    entrar(c)
    n = comprar(c)
    db.session.get(Order, n).payments[0].status = PaymentStatus.REFUNDED
    mudar(n, OrderStatus.CANCELLED)
    assert "foi devolvido" in html(c, f"/checkout/pedido/{n}")


def test_hora_de_brasilia():
    assert data_hora(datetime(2026, 12, 24, 0, 27)) == "23/12/2026 às 21:27" and data_hora(None) == ""
