"""[back-28-paginas-legais] Privacidade, termos e trocas."""
import re

import pytest

from app.models import Order, OrderItem, OrderStatus, Product, User

PAGINAS = ["/privacidade", "/termos", "/trocas"]


def pagina(client, url):
    r = client.get(url)
    assert r.status_code == 200
    return r.get_data(as_text=True)


@pytest.fixture
def loja(app, monkeypatch):
    dados = dict(app.config["LOJA"], nome_legal="", documento="", endereco="", email="", hospedagem="", textos_aprovados="")
    monkeypatch.setitem(app.config, "LOJA", dados)
    return dados


@pytest.mark.parametrize("url", PAGINAS)
def test_indice_aponta_para_partes_que_existem(client, url):
    html = pagina(client, url)
    indice = re.search(r'legal__indice.*?</nav>', html, re.S).group()
    ids = re.findall(r'href="#([^"]+)"', indice)
    assert ids and ids == re.findall(r'<section id="([^"]+)"', html)


@pytest.mark.parametrize("url", PAGINAS)
def test_sem_aprovacao_aparece_como_rascunho(client, loja, url):
    assert "Rascunho." in pagina(client, url)
    loja["textos_aprovados"] = "10/02/2027"
    html = pagina(client, url)
    assert "Rascunho." not in html and "Versão 1, de 10/02/2027" in html


def test_dado_que_falta_aparece_marcado_e_nunca_inventado(client, loja):
    html = pagina(client, "/termos")
    assert html.count("legal__falta") == 4
    assert "rodape__vendedor" not in html
    loja.update(nome_legal="Loja de Teste", documento="00.000.000/0000-00", endereco="Rua de Teste, 1", email="oi@example.com", hospedagem="Servidor, Brasil")
    assert "legal__falta" not in pagina(client, "/termos") + pagina(client, "/privacidade") + pagina(client, "/trocas")
    inicio = pagina(client, "/")
    assert "Loja de Teste · 00.000.000/0000-00 · Rua de Teste, 1 · oi@example.com" in inicio


def test_rodape_leva_as_tres_paginas(client):
    html = pagina(client, "/")
    for url in PAGINAS:
        assert f'href="{url}"' in html


def test_prazos_vem_da_configuracao(app, client, monkeypatch):
    monkeypatch.setitem(app.config, "DIAS_PARA_POSTAR", 7)
    monkeypatch.setitem(app.config, "MINUTOS_PARA_PAGAR", 45)
    html = pagina(client, "/termos")
    assert "em até 7 dias úteis" in html and "por 45 minutos" in html


def test_cadastro_e_fechamento_mostram_as_regras(client):
    assert 'href="/privacidade"' in pagina(client, "/conta/cadastro")
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    html = pagina(client, "/checkout/")
    assert "Ao seguir para o pagamento" in html


def test_trocas_leva_o_numero_do_pedido_e_ignora_lixo(client):
    assert "do%20pedido%2012." in pagina(client, "/trocas?pedido=12")
    assert "<script>x" not in pagina(client, "/trocas?pedido=<script>x")


def test_so_quem_comprou_ve_o_link_de_desistir(client, app):
    from app.extensions import db
    pedido = Order(customer_name="Ana Lima", customer_email="ana@example.com", shipping_address="Rua A", status=OrderStatus.PAID, total_cents=8900)
    pedido.items.append(OrderItem(product=db.session.get(Product, 1), product_name="Vaso Azul", unit_price_cents=8900, quantity=1))
    db.session.add(pedido)
    db.session.commit()
    link = f'/trocas?pedido={pedido.id}"'
    assert link not in pagina(client, f"/checkout/pedido/{pedido.id}")
    with client.session_transaction() as s:
        s["pedidos"] = [pedido.id]
    for situacao, aparece in ((OrderStatus.PAID, True), (OrderStatus.SHIPPED, True), (OrderStatus.DELIVERED, True), (OrderStatus.CANCELLED, False)):
        pedido.status = situacao
        db.session.commit()
        assert (link in pagina(client, f"/checkout/pedido/{pedido.id}")) is aparece


def test_email_da_compra_leva_as_condicoes(app):
    from app.extensions import db
    from app.services.email_service import EmailService
    pedido = Order(customer_name="Ana Lima", customer_email="ana@example.com", shipping_address="Rua A", total_cents=8900)
    db.session.add(pedido)
    db.session.commit()
    with app.test_request_context():
        assert EmailService().pedido_pago(pedido)
    html = app.extensions["emails"][-1]["html"]
    assert f"/trocas?pedido={pedido.id}" in html and "/termos" in html


def test_o_site_so_usa_o_cookie_que_a_pagina_conta(client):
    """Se alguém puser outro cookie, este teste lembra de atualizar a página de Privacidade."""
    u = User(name="Ana", email="ana@example.com")
    u.set_password("senha12345")
    from app.extensions import db
    db.session.add(u)
    db.session.commit()
    nomes = set()
    for r in (client.get("/"), client.post("/carrinho/adicionar/1", data={"quantity": 1}), client.get("/checkout/"),
              client.post("/conta/entrar", data={"email": "ana@example.com", "password": "senha12345"}), client.get("/conta/")):
        nomes |= {c.split("=", 1)[0] for c in r.headers.getlist("Set-Cookie")}
    assert nomes == {"session"}
