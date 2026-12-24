"""[back-24-pagamento-real] Mercado Pago, estoque da última peça e devolução. Nada aqui usa a internet."""
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.extensions import db
from app.models import Order, OrderStatus, Payment, PaymentStatus, Product
from app.services.order_service import OrderService
from app.services.payment_service import PaymentService
from app.services.payments import mercadopago_gateway
from app.utils import limites  # [back-30-correcoes-do-scan]
from tests.test_frete import BOM


class SdkFalso:
    """Imita a biblioteca do Mercado Pago, com as respostas no formato da documentação."""

    def __init__(self):
        self.criadas, self.pagamentos, self.falha, self.buscas = [], {}, None, 0

    def __call__(self, token, request_options=None):
        return self

    preference = payment = user = lambda self: self

    def create(self, dados):
        if self.falha:
            raise self.falha
        self.criadas.append(dados)
        return {"status": 201, "response": {"id": "pref", "init_point": f"https://mp.example.com/{len(self.criadas)}"}}

    def get(self, numero=None):
        if self.falha:
            raise self.falha
        if numero is None:
            return {"status": 200, "response": {"site_id": "MLB", "tags": ["test_user"], "email": "dona@example.com"}}
        if numero not in self.pagamentos:
            return {"status": 404, "response": {"message": "not found"}}
        return {"status": 200, "response": self.pagamentos[numero]}

    def search(self, filtros):
        self.buscas += 1
        if self.falha:
            raise self.falha
        return {"status": 200, "response": {"results": list(self.pagamentos.values())}}

    def pagar(self, numero, status, valor=None, **mais):
        """Registra um pagamento, como se a cliente tivesse pago na página do Mercado Pago."""
        self.pagamentos[str(numero)] = {
            "id": int(numero), "status": status, "transaction_amount": pedido().total_cents / 100 if valor is None else valor,
            "currency_id": "BRL", "external_reference": pedido().payments[0].external_id, "live_mode": False,
            "payment_type_id": "bank_transfer", "payer": {"identification": {"number": "52998224725"}}, **mais}


@pytest.fixture
def mp(app, monkeypatch):
    sdk = SdkFalso()
    monkeypatch.setattr(mercadopago_gateway.mercadopago, "SDK", sdk)
    app.config.update(PAYMENT_PROVIDER="mercadopago", MERCADOPAGO_ACCESS_TOKEN="APP_USR-teste", MERCADOPAGO_WEBHOOK_SECRET="segredo",
                      BASE_URL="https://loja.example.com")
    return sdk


def pedido(numero=1):
    db.session.expire_all()
    return db.session.get(Order, numero)


def estoque():
    db.session.expire_all()
    return db.session.get(Product, 1).stock


def comprar(c, quantidade=1):
    c.post("/carrinho/adicionar/1", data={"quantity": quantidade})
    c.post("/checkout/frete", data={"cep": "01310-100"})
    return c.post("/checkout/", data=BOM)


def avisar(c, numero, segredo="segredo", request_id="abc", corpo=None):
    texto = f"id:{numero};" + (f"request-id:{request_id};" if request_id else "") + "ts:1742505638683;"
    cab = {"x-signature": "ts=1742505638683,v1=" + hmac.new(segredo.encode(), texto.encode(), hashlib.sha256).hexdigest()}
    if request_id:
        cab["x-request-id"] = request_id
    return c.post(f"/pagamentos/webhook?data.id={numero}&type=payment", headers=cab,
                  json=corpo if corpo is not None else {"type": "payment", "data": {"id": str(numero)}}).status_code


def test_cobranca_leva_tudo_que_o_mercado_pago_pede(client, mp):
    r = comprar(client, 2)
    assert r.status_code == 302 and r.location == "https://mp.example.com/1"
    p = mp.criadas[0]
    assert round(sum(i["unit_price"] * i["quantity"] for i in p["items"]) * 100) == pedido().total_cents
    assert p["external_reference"].startswith("pedido-1-") and p["external_reference"] == pedido().payments[0].external_id
    assert p["notification_url"].startswith("https://loja.example.com/pagamentos/webhook") and p["auto_return"] == "approved"
    assert p["payment_methods"]["excluded_payment_types"] == [{"id": "ticket"}]
    falta = datetime.fromisoformat(p["date_of_expiration"]) - datetime.now(timezone.utc)
    assert timedelta(minutes=59) < falta <= timedelta(minutes=60)


def test_no_computador_nao_manda_o_que_o_mercado_pago_recusa(client, mp, app):
    app.config["BASE_URL"] = "http://localhost:5000"
    comprar(client)
    assert "notification_url" not in mp.criadas[0] and "auto_return" not in mp.criadas[0]


def test_aviso_aprova_uma_vez_so_e_nao_guarda_dados_da_cliente(client, mp):
    comprar(client, 2)
    mp.pagar(11, "approved")
    assert avisar(client, 11) == 200 and avisar(client, 11) == 200
    assert pedido().status == OrderStatus.PAID and estoque() == 1
    assert "52998224725" not in str(pedido().payments[0].raw_response)


def test_recusado_atrasado_nao_apaga_o_aprovado(client, mp):
    comprar(client)
    mp.pagar(11, "rejected")
    avisar(client, 11)
    html = client.get("/checkout/pedido/1").get_data(as_text=True)
    assert "não foi aprovado" in html and "Tentar de novo" in html
    mp.pagar(12, "approved")
    avisar(client, 12), avisar(client, 11)
    assert pedido().status == OrderStatus.PAID and pedido().payments[0].status == PaymentStatus.APPROVED


@pytest.mark.parametrize("mais", [{"valor": 1.0}, {"currency_id": "ARS"}, {"external_reference": "pedido-1-outro"}])
def test_valor_moeda_ou_pedido_errado_nao_libera(client, mp, mais):
    comprar(client)
    mp.pagar(11, "approved", **mais)
    assert avisar(client, 11) == 200
    assert pedido().status == OrderStatus.PENDING and estoque() == 3
    if "valor" in mais:
        assert "R$ 1,00" in PaymentService.avisos(pedido())[0]


def test_aviso_falso_ou_estranho(client, mp, app):
    comprar(client)
    mp.pagar(11, "approved")
    assert avisar(client, 11, segredo="errado") == 400
    assert client.post("/pagamentos/webhook?data.id=11", json={"type": "payment"}).status_code == 400
    assert client.post("/pagamentos/webhook?data.id=11", json={}, headers={"x-signature": "ts=1,v1=ç"}).status_code == 400
    app.config["MERCADOPAGO_WEBHOOK_SECRET"] = ""
    assert avisar(client, 11, segredo="") == 400
    app.config["MERCADOPAGO_WEBHOOK_SECRET"] = "segredo"
    assert avisar(client, 11, corpo=[1]) == 200 and avisar(client, 11, corpo={"type": "plan"}) == 200
    assert pedido().status == OrderStatus.PENDING
    assert avisar(client, 11, request_id="") == 200  # sem request-id, ele sai do texto assinado
    assert pedido().status == OrderStatus.PAID


def test_mercado_pago_fora_do_ar_pede_para_avisar_de_novo(client, mp):
    comprar(client)
    mp.pagar(11, "approved")
    mp.falha = TimeoutError()
    assert avisar(client, 11) == 503
    mp.falha = None
    assert avisar(client, 99) == 503  # pagamento que ele não achou
    assert avisar(client, 11) == 200 and pedido().status == OrderStatus.PAID


def test_falha_ao_abrir_o_pagamento_deixa_tentar_de_novo(client, mp):
    mp.falha = ConnectionError()
    r = comprar(client)
    assert r.location.endswith("/checkout/pedido/1")
    html = client.get(r.location).get_data(as_text=True)
    assert "Tente de novo em instantes" in html and "Ir para o pagamento" in html
    mp.falha = None
    assert client.post("/checkout/pedido/1/pagar").location == "https://mp.example.com/1"
    assert client.post("/checkout/pedido/1/pagar").location == "https://mp.example.com/1"  # mesmo link, não cobra duas vezes
    assert len(mp.criadas) == 1 and Payment.query.count() == 1


def test_link_vencido_vira_outro_com_a_mesma_referencia(client, mp):
    comprar(client)
    p = pedido().payments[0]
    p.raw_response = {**p.raw_response, "vence": 1, "pagamentos": {"5": {"situacao": "rejected", "centavos": 1, "moeda": "BRL"}}}
    db.session.commit()
    assert client.post("/checkout/pedido/1/pagar").location == "https://mp.example.com/2"
    assert mp.criadas[0]["external_reference"] == mp.criadas[1]["external_reference"]
    assert "5" in pedido().payments[0].raw_response["pagamentos"]


def test_so_quem_comprou_abre_o_pagamento(client, mp, app):
    comprar(client)
    assert app.test_client().post("/checkout/pedido/1/pagar").status_code == 404


def test_pagina_do_pedido_confere_sozinha_sem_exagerar(client, mp, app, monkeypatch):
    comprar(client)
    client.get("/checkout/pedido/1"), client.get("/checkout/pedido/1")
    assert mp.buscas == 1
    mp.pagar(11, "approved")
    # [back-30-correcoes-do-scan] antes: zerava o horário guardado no cookie, que era a própria falha. Agora passam 21 segundos.
    agora = limites.time.time()
    monkeypatch.setattr(limites.time, "time", lambda: agora + 21)
    assert "Compra aprovada" in client.get("/checkout/pedido/1").get_data(as_text=True)
    app.test_client().get("/checkout/pedido/1")
    assert mp.buscas == 2  # visitante não dispara consulta


# ---------- Última peça ----------
def test_peca_fica_guardada_para_quem_esta_pagando(client, app):
    comprar(client, 3)
    outra = app.test_client()
    r = comprar(outra)
    assert r.location.endswith("/carrinho/") and "outra pessoa está pagando" in outra.get("/carrinho/").get_data(as_text=True)
    assert Order.query.count() == 1
    assert comprar(client, 1).status_code == 302 and Order.query.count() == 2  # a própria pessoa pode refazer
    for o in Order.query:
        o.created_at = datetime.now(timezone.utc) - timedelta(minutes=61)
    db.session.commit()
    comprar(outra)
    assert Order.query.count() == 3


def test_pagou_depois_que_a_peca_acabou(client, mp):
    comprar(client, 3)
    db.session.get(Product, 1).stock = 1
    db.session.commit()
    assert client.post("/checkout/pedido/1/pagar").location.endswith("/checkout/pedido/1")
    mp.pagar(11, "approved")
    avisar(client, 11)
    assert estoque() == -2 and "vendida a mais" in PaymentService.avisos(pedido())[0]
    assert "Esgotada" in client.get("/loja").get_data(as_text=True)


# ---------- Devolução ----------
@pytest.mark.parametrize("status", ["refunded", "charged_back"])
def test_dinheiro_devolvido_cancela_e_a_peca_volta(client, mp, status):
    comprar(client, 2)
    mp.pagar(11, "approved")
    avisar(client, 11)
    o = pedido()
    o.label_id, o.label_status = "x", "released"
    db.session.commit()
    mp.pagar(11, status)
    avisar(client, 11), avisar(client, 11)
    assert pedido().status == OrderStatus.CANCELLED and estoque() == 3
    assert "Cancele também a etiqueta" in PaymentService.avisos(pedido())[0]


def test_devolvido_depois_de_enviado_nao_muda_o_pedido(client, mp):
    comprar(client)
    mp.pagar(11, "approved")
    avisar(client, 11)
    OrderService().update_status(pedido(), OrderStatus.SHIPPED)
    mp.pagar(11, "refunded")
    avisar(client, 11)
    assert pedido().status == OrderStatus.SHIPPED and pedido().payments[0].status == PaymentStatus.REFUNDED and estoque() == 2


def test_situacao_mudada_a_mao_acerta_o_estoque(client):
    comprar(client, 2)
    for novo, resta in ((OrderStatus.PAID, 1), (OrderStatus.SHIPPED, 1), (OrderStatus.CANCELLED, 3), (OrderStatus.CANCELLED, 3), (OrderStatus.PAID, 1)):
        OrderService().update_status(pedido(), novo)
        assert estoque() == resta


# ---------- Painel, comando e site de verdade ----------
def test_painel_mostra_o_que_resolver(client, mp):
    comprar(client)
    mp.pagar(11, "approved", transaction_amount_refunded=10), mp.pagar(12, "approved", payment_type_id="credit_card")
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    client.post("/admin/pedidos/1/pagamento/conferir")
    html = client.get("/admin/pedidos/1").get_data(as_text=True)
    assert "pagou duas vezes" in html and "Número 11" in html and "Cartão de crédito" in html
    assert "R$ 10,00 devolvidos" in html and "Pagamento de teste" in html
    assert "pagou duas vezes" in client.get("/admin/").get_data(as_text=True)
    OrderService().update_status(pedido(), OrderStatus.CANCELLED)
    assert "o pedido está cancelado" in PaymentService.avisos(pedido())[0]


def test_comando_confere_a_conta_sem_mostrar_dados(app, mp):
    r = app.test_cli_runner().invoke(args=["conferir-mercadopago"])
    assert r.exit_code == 0 and "de TESTE" in r.output and "dona@example.com" not in r.output and "APP_USR" not in r.output
    mp.falha = ValueError()
    r = app.test_cli_runner().invoke(args=["conferir-mercadopago"])
    assert r.exit_code == 1 and "não aceitou o token" in r.output


def test_site_de_verdade_nunca_aprova_de_graca(client, app, monkeypatch):
    monkeypatch.setattr("config.ProductionConfig.SECRET_KEY", "chave-so-do-teste")  # [back-27-seguranca] sem chave própria, o site não sobe mais
    monkeypatch.setattr("config.ProductionConfig.PROXIES", 1)  # [back-30-correcoes-do-scan] agora é obrigatória
    assert create_app("production").config["PAGAMENTO_SIMULADO"] is False
    comprar(client)
    numero = pedido().payments[0].external_id
    app.config["PAGAMENTO_SIMULADO"] = False
    assert client.post(f"/pagamentos/fake/{numero}").status_code == 404
    assert client.post("/pagamentos/webhook", json={"external_id": numero}).status_code == 503
    assert pedido().status == OrderStatus.PENDING
