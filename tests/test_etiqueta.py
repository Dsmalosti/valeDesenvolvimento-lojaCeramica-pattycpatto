"""[back-23-etiqueta-no-painel] Etiqueta e rastreio pela SuperFrete."""
import hashlib
import hmac
import io
import json
import urllib.error

import pytest
from flask import g

from app.extensions import db
from app.models import Order, OrderStatus, User
from app.services import shipping_service
from app.services.order_service import OrderService
from app.services.shipping_service import ShippingService
from tests.test_frete import BOM

PDF = "https://sandbox.superfrete.com/_etiqueta/pdf/abc"


@pytest.fixture
def pago(client):
    """Um pedido pago, com a dona da loja logada."""
    client.post("/carrinho/adicionar/1", data={"quantity": 2})
    client.post("/checkout/frete", data={"cep": "01310-100"})
    client.post("/checkout/", data={**BOM, "complement": "Ap 12"})
    OrderService().mark_paid(db.session.get(Order, 1))
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    return client


@pytest.fixture
def superfrete(app, monkeypatch):
    """SuperFrete de mentira: guarda o que o site pediu e devolve as respostas da documentação."""
    app.config.update(SHIPPING_PROVIDER="superfrete", SUPERFRETE_TOKEN="teste", LOJA_CEP="01153-000", REMETENTE_NOME="Loja Patty",
                      REMETENTE_RUA="Rua A", REMETENTE_BAIRRO="Centro", REMETENTE_CIDADE="São Paulo", REMETENTE_ESTADO="SP",
                      SUPERFRETE_WEBHOOK_SECRET="segredo")
    pedidos, respostas = [], {"cart": {"id": "abc123", "price": 20, "status": "pending"},
                              "order": {"status": "released", "tracking": "AA123456789BR"}, "tag": {"url": PDF}}

    def responde(req, timeout):
        parte = req.full_url.split("/api/v0/")[1].split("/")[0]
        pedidos.append((parte, json.loads(req.data) if req.data else None))
        if isinstance(respostas[parte], Exception):
            raise respostas[parte]
        return io.BytesIO(json.dumps(respostas[parte]).encode())
    monkeypatch.setattr(shipping_service.urllib.request, "urlopen", responde)
    return pedidos, respostas


def pedido():
    db.session.expire_all()
    return db.session.get(Order, 1)


def clicar(c, acao):
    return c.post(f"/admin/pedidos/1/{acao}", follow_redirects=acao != "etiqueta/imprimir").get_data(as_text=True)


def test_caminho_inteiro(pago, superfrete):
    pedidos, respostas = superfrete
    assert "Gerar etiqueta" in pago.get("/admin/pedidos/1").get_data(as_text=True)
    assert "Pagar na SuperFrete" in clicar(pago, "etiqueta")
    envio = pedidos[0][1]
    assert envio["to"] == {"address": "Avenida Paulista", "number": "1000", "complement": "Ap 12", "district": "Bela Vista",
                           "city": "São Paulo", "state_abbr": "SP", "postal_code": "01310100", "name": "Ana Lima",
                           "document": "52998224725", "phone": "11987654321", "email": "ana@example.com"}
    assert envio["from"]["postal_code"] == "01153000" and "document" not in envio["from"]
    assert envio["service"] == 2 and envio["volumes"] == {"height": 12, "width": 18, "length": 22, "weight": 0.7}
    assert envio["products"] == [{"name": "Vaso Azul", "quantity": 2, "unitary_value": 89.0}]
    assert envio["options"]["non_commercial"] is True

    assert "já tem etiqueta" in clicar(pago, "etiqueta")  # segundo clique não cria outra
    assert "Imprimir etiqueta" in clicar(pago, "etiqueta/atualizar")
    assert pedido().tracking_code == "AA123456789BR" and pedido().status == OrderStatus.PAID
    r = pago.post("/admin/pedidos/1/etiqueta/imprimir")
    assert r.status_code == 302 and r.location == PDF
    assert [p for p, _ in pedidos] == ["cart", "order", "tag"]  # nunca "checkout", que gastaria o saldo

    respostas["order"] = {"status": "canceled", "tracking": None}
    assert "Gerar etiqueta" in clicar(pago, "etiqueta/atualizar")
    respostas["cart"] = {"id": "nova", "status": "pending"}
    clicar(pago, "etiqueta")
    assert pedido().label_id == "nova" and pedido().tracking_code is None


@pytest.mark.parametrize("url", ["https://superfrete.com.golpe.com/x", "http://web.superfrete.com/x", "javascript:alert(1)", ""])
def test_so_abre_etiqueta_da_superfrete(pago, superfrete, url):
    clicar(pago, "etiqueta"), clicar(pago, "etiqueta/atualizar")
    superfrete[1]["tag"] = {"url": url}
    assert "/admin/pedidos/1" in pago.post("/admin/pedidos/1/etiqueta/imprimir").location


@pytest.mark.parametrize("falha", [urllib.error.HTTPError("x", 400, "CPF 52998224725", {}, None), TimeoutError(), ["x"], {}])
def test_falha_nao_guarda_etiqueta_nem_registra_dados(pago, superfrete, falha, caplog):
    superfrete[1]["cart"] = falha
    assert "SuperFrete" in clicar(pago, "etiqueta")
    assert pedido().label_id is None and "52998224725" not in caplog.text


def test_pedido_que_nao_pode_ter_etiqueta(pago, superfrete, app):
    o = pedido()
    o.status = OrderStatus.PENDING
    db.session.commit()
    assert "só pode ser feita em pedido pago" in clicar(pago, "etiqueta")
    o = pedido()
    o.status, o.ship_to = OrderStatus.PAID, None
    db.session.commit()
    html = clicar(pago, "etiqueta")
    assert "não tem os dados" in html and "Gerar etiqueta" not in html
    assert not superfrete[0]


def test_sem_endereco_de_quem_envia(pago, superfrete, app):
    app.config["REMETENTE_RUA"] = ""
    assert "Avise a Vale Tec" in clicar(pago, "etiqueta") and not superfrete[0]


def test_rastreio_colado_a_mao(pago):
    assert "Confira o código" in clicar_codigo(pago, "<script>")
    clicar_codigo(pago, " aa 123456789 br ")
    assert pedido().tracking_code == "AA123456789BR"


def clicar_codigo(c, codigo):
    return c.post("/admin/pedidos/1/rastreio", data={"codigo": codigo}, follow_redirects=True).get_data(as_text=True)


def test_demonstracao_nao_chama_a_superfrete(pago, monkeypatch):
    monkeypatch.setattr(shipping_service.urllib.request, "urlopen", None)
    clicar(pago, "etiqueta"), clicar(pago, "etiqueta/atualizar")
    assert "não vale para postar" in clicar(pago, "etiqueta/imprimir")


@pytest.mark.parametrize("acao", ["etiqueta", "etiqueta/atualizar", "etiqueta/imprimir", "rastreio"])
def test_so_a_dona_da_loja(app, pago, acao):
    # O teste usa um contexto só, e o Flask-Login guarda nele quem entrou por último: limpar antes de trocar de pessoa.
    g.pop("_login_user", None)
    visitante = app.test_client()
    assert "/conta/entrar" in visitante.post(f"/admin/pedidos/1/{acao}", data={"codigo": "AA123456789BR"}).location
    cliente = User(name="Bia Reis", email="bia@example.com")
    cliente.set_password("senha12345")
    db.session.add(cliente)
    db.session.commit()
    visitante.post("/conta/entrar", data={"email": "bia@example.com", "password": "senha12345"})
    assert visitante.post(f"/admin/pedidos/1/{acao}", data={"codigo": "AA123456789BR"}).status_code == 403
    g.pop("_login_user", None)
    assert pago.get(f"/admin/pedidos/1/{acao}").status_code == 405
    assert pedido().label_id is None and pedido().tracking_code is None


@pytest.mark.parametrize("pacotes, caixa", [
    ([{"dimensions": {"height": "2", "width": "11", "length": "16"}, "weight": "0.3"}], {"height": 2, "width": 11, "length": 16, "weight": 0.3}),
    ([], None), ([{}, {}], None), ({"x": 1}, None), ([{"dimensions": [], "weight": "1"}], None), (None, None)])
def test_caixa_estranha_nao_derruba_o_frete(pacotes, caixa):
    o = ShippingService._option({"id": 1, "name": "PAC", "price": 18.61, "delivery_time": 5, "packages": pacotes})
    assert o["cents"] == 1861 and o["box"] == caixa


# ---------- Aviso automático ----------
def avisar(c, corpo, segredo="segredo"):
    corpo = json.dumps(corpo).encode()
    return c.post("/envios/webhook", data=corpo, headers={
        "X-ME-Signature": hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()}).status_code


def test_aviso_muda_a_situacao_e_nao_volta_atras(pago, superfrete):
    _, respostas = superfrete
    clicar(pago, "etiqueta")
    aviso = {"event": "order.posted", "data": {"id": "abc123"}}
    respostas["order"] = {"status": "posted", "tracking": "AA123456789BR"}
    assert avisar(pago, aviso) == 200 and pedido().status == OrderStatus.SHIPPED
    respostas["order"] = {"status": "delivered", "tracking": "AA123456789BR"}
    assert avisar(pago, aviso) == 200 and pedido().status == OrderStatus.DELIVERED
    respostas["order"] = {"status": "posted", "tracking": "AA123456789BR"}
    assert avisar(pago, aviso) == 200 and pedido().status == OrderStatus.DELIVERED
    respostas["order"] = TimeoutError()
    assert avisar(pago, aviso) == 503


def test_aviso_falso_e_recusado(pago, superfrete, app):
    clicar(pago, "etiqueta")
    feitos = len(superfrete[0])
    aviso = {"event": "order.delivered", "data": {"id": "abc123"}}
    assert avisar(pago, aviso, "errado") == 400
    assert pago.post("/envios/webhook", json=aviso).status_code == 400
    assert pago.post("/envios/webhook", json=aviso, headers={"X-ME-Signature": "ç"}).status_code == 400
    app.config["SUPERFRETE_WEBHOOK_SECRET"] = ""
    assert avisar(pago, aviso, "") == 400
    assert len(superfrete[0]) == feitos and pedido().status == OrderStatus.PAID
    app.config["SUPERFRETE_WEBHOOK_SECRET"] = "segredo"
    assert avisar(pago, {"data": {"id": "outra"}}) == 200 and avisar(pago, [1]) == 200


def test_ligar_avisos(app, superfrete):
    superfrete[1]["webhook"] = {"secret_token": "novo-segredo"}
    r = app.test_cli_runner().invoke(args=["ligar-avisos-superfrete"])
    assert r.exit_code and not superfrete[0]  # sem https não liga
    app.config["BASE_URL"] = "https://loja.example.com/"
    r = app.test_cli_runner().invoke(args=["ligar-avisos-superfrete"])
    assert "SUPERFRETE_WEBHOOK_SECRET=novo-segredo" in r.output
    assert superfrete[0][0][1]["url"] == "https://loja.example.com/envios/webhook"


def test_fechamento_pede_sobrenome_e_limites_da_etiqueta(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    client.post("/checkout/frete", data={"cep": "01310-100"})
    for campo, valor, aviso in (("name", "Ana", "nome e sobrenome"), ("complement", "x" * 21, "até 20 letras"), ("street", "x" * 51, "até 50 letras")):
        assert aviso in client.post("/checkout/", data={**BOM, campo: valor}).get_data(as_text=True)
    assert Order.query.count() == 0
