"""[back-17-frete-e-dados-de-entrega] Frete calculado no servidor, CPF e celular no pedido."""
import io
import json
import urllib.error

import pytest

from app.blueprints.checkout.forms import cpf_valido
from app.extensions import db
from app.models import Order, Product
from app.services import shipping_service
from app.services.metrics_service import MetricsService
from app.services.payments.mercadopago_gateway import MercadoPagoGateway

BOM = {"name": "Ana Lima", "email": "ana@example.com", "cpf": "529.982.247-25", "phone": "+55 (11) 98765-4321",
       "cep": "01310-100", "street": "Avenida Paulista", "number": "1000", "district": "Bela Vista",
       "city": "São Paulo", "state": "SP", "shipping": "2"}


@pytest.fixture
def sacola(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 2})
    return client


def cotar(client, cep="01310-100"):
    return client.post("/checkout/frete", data={"cep": cep}).get_data(as_text=True)


def test_pedido_guarda_frete_cpf_e_celular(sacola):
    html = cotar(sacola)
    assert "PAC" in html and "SEDEX" in html and "R$ 18,90" in html
    assert sacola.post("/checkout/", data=BOM).status_code == 302
    o = db.session.get(Order, 1)
    assert (o.customer_cpf, o.customer_phone) == ("52998224725", "11987654321")
    assert (o.shipping_service, o.shipping_cents, o.shipping_days) == ("SEDEX", 3118, 2)
    assert o.items_cents == 17800 and o.total_cents == 20918
    assert o.payments[0].amount_cents == 20918  # o que é cobrado


def test_navegador_nao_manda_no_preco(sacola):
    cotar(sacola)
    sacola.post("/checkout/", data={**BOM, "shipping_cents": "1", "price": "0"})
    assert db.session.get(Order, 1).shipping_cents == 3118


@pytest.mark.parametrize("muda", [{"shipping": ""}, {"shipping": "99"}, {"cep": "69900-000"}])
def test_entrega_que_nao_foi_cotada_nao_passa(sacola, muda):
    cotar(sacola)
    html = sacola.post("/checkout/", data={**BOM, **muda}).get_data(as_text=True)
    assert "Confira a entrega escolhida" in html and 'name="shipping"' in html
    assert Order.query.count() == 0


def test_mudar_a_sacola_ou_esperar_demais_cota_de_novo(sacola, monkeypatch):
    cotar(sacola)
    sacola.post("/carrinho/atualizar/1", data={"quantity": 1})
    assert sacola.post("/checkout/", data=BOM).status_code == 200
    agora = shipping_service.time.time()
    monkeypatch.setattr(shipping_service.time, "time", lambda: agora + 31 * 60)
    assert sacola.post("/checkout/", data=BOM).status_code == 200
    assert Order.query.count() == 0


@pytest.mark.parametrize("campo, valor", [("cpf", "111.111.111-11"), ("cpf", "529.982.247-24"), ("cpf", ""),
                                          ("phone", "98765-4321"), ("phone", "(11) 18765-4321")])
def test_cpf_e_celular_errados(sacola, campo, valor):
    cotar(sacola)
    assert 'aria-invalid="true"' in sacola.post("/checkout/", data={**BOM, campo: valor}).get_data(as_text=True)
    assert Order.query.count() == 0


def test_cpf_com_digito_zero():
    assert cpf_valido("12345678909") and not cpf_valido("12345678900")


def test_cep_ruim_e_sacola_vazia(client):
    assert "sacola está vazia" in cotar(client)
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    assert "8 números" in cotar(client, "123")


# ---------- SuperFrete, com a resposta no formato da documentação ----------
RESPOSTA = [{"id": 2, "name": "SEDEX", "price": 30.005, "delivery_time": 1, "delivery_range": {"min": 1, "max": 2}},
            {"id": 1, "name": "PAC", "price": 18.61, "delivery_time": 5, "delivery_range": {"min": 5, "max": 5}},
            {"id": 17, "name": "Mini Envios", "error": "Dimensões acima do limite"}]


@pytest.fixture
def superfrete(app, monkeypatch):
    """Troca a internet por uma resposta fixa. Devolve (chamadas feitas, resposta que pode ser trocada)."""
    app.config.update(SHIPPING_PROVIDER="superfrete", SUPERFRETE_TOKEN="teste", LOJA_CEP="01153-000")
    chamadas, resposta = [], [RESPOSTA]

    def responde(req, timeout):
        chamadas.append(json.loads(req.data))
        if isinstance(resposta[0], Exception):
            raise resposta[0]
        return io.BytesIO(json.dumps(resposta[0]).encode())

    monkeypatch.setattr(shipping_service.urllib.request, "urlopen", responde)
    return chamadas, resposta


def test_superfrete_manda_peso_e_medidas_e_guarda_a_cotacao(sacola, superfrete):
    chamadas, _ = superfrete
    p = db.session.get(Product, 1)
    p.weight_g, p.height_cm, p.width_cm, p.length_cm = 80, 4, 11, 16
    db.session.commit()
    html = cotar(sacola)
    assert html.index("PAC") < html.index("SEDEX") and "Mini Envios" not in html and "R$ 30,01" in html
    assert "demonstração" not in html
    assert chamadas[0]["products"] == [{"quantity": 2, "weight": 0.08, "height": 4, "width": 11, "length": 16}]
    assert chamadas[0]["from"] == {"postal_code": "01153000"} and chamadas[0]["to"] == {"postal_code": "01310100"}
    cotar(sacola)
    assert len(chamadas) == 1  # a segunda vez usa a cotação guardada


@pytest.mark.parametrize("falha", [urllib.error.URLError("fora"), TimeoutError(), {"message": "token inválido"}, ["x"], []])
def test_superfrete_fora_do_ar_nao_derruba_o_site(sacola, superfrete, falha):
    superfrete[1][0] = falha
    html = cotar(sacola)
    assert "WhatsApp" in html and 'type="radio"' not in html
    assert sacola.post("/checkout/", data=BOM).status_code == 200 and Order.query.count() == 0


def test_superfrete_sem_token(sacola, superfrete, app):
    app.config["SUPERFRETE_TOKEN"] = ""
    assert "Não deu para calcular" in cotar(sacola) and not superfrete[0]


# ---------- Quem usa o total do pedido ----------
def test_mercado_pago_cobra_o_frete(sacola, app):
    cotar(sacola)
    sacola.post("/checkout/", data=BOM)
    enviado = {}

    class Falso:
        def preference(self):
            return self

        def create(self, p):
            enviado.update(p)
            return {"status": 201, "response": {"init_point": "https://exemplo"}}

    gateway = MercadoPagoGateway({**app.config, "MERCADOPAGO_ACCESS_TOKEN": "teste"})
    gateway.sdk = Falso()
    pedido = db.session.get(Order, 1)
    with app.test_request_context():
        gateway.create_checkout(pedido)
    assert round(sum(i["unit_price"] * i["quantity"] for i in enviado["items"]) * 100) == pedido.total_cents
    assert enviado["items"][-1]["title"] == "Entrega SEDEX"


def test_vendas_nao_contam_o_frete_e_painel_mostra_os_dados(sacola):
    cotar(sacola)
    sacola.post(sacola.post("/checkout/", data=BOM).location)  # aprova no pagamento simulado
    assert MetricsService().mes()["total_cents"] == 17800
    sacola.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    html = sacola.get("/admin/pedidos/1").get_data(as_text=True)
    assert "529.982.247-25" in html and "wa.me/5511987654321" in html
    assert "Entrega SEDEX" in html and "R$ 31,18" in html
    assert "falta peso ou medida" in sacola.get("/admin/produtos").get_data(as_text=True)


# [back-22-superfrete] comando que confere a conta
def _conta(monkeypatch, app, usuario):
    app.config.update(SHIPPING_PROVIDER="superfrete", SUPERFRETE_TOKEN="segredo-teste", SUPERFRETE_CONTATO="teste@example.com",
                      LOJA_CEP="01153-000")
    pedidos = []

    def responde(req, timeout):
        pedidos.append((req.get_method(), req.full_url))
        if isinstance(usuario, Exception) and "user" in req.full_url:
            raise usuario
        dados = usuario if "user" in req.full_url else [{"id": 1, "name": "PAC", "price": 21.5, "delivery_time": 6}]
        return io.BytesIO(json.dumps(dados).encode())
    monkeypatch.setattr(shipping_service.urllib.request, "urlopen", responde)
    return pedidos


def test_conferir_superfrete_certo_sem_mostrar_dados(app, monkeypatch):
    pedidos = _conta(monkeypatch, app, {"balance": 12.5, "document": "52998224725", "firstname": "Fulana"})
    r = app.test_cli_runner().invoke(args=["conferir-superfrete"])
    assert r.exit_code == 0 and "Saldo: R$ 12,50" in r.output and "PAC: R$ 21,50, 6 dias úteis" in r.output
    assert not any(x in r.output for x in ("segredo-teste", "52998224725", "Fulana"))
    assert [u.split("/api/v0/")[1] for _, u in pedidos] == ["user", "calculator"]  # nada que crie ou pague etiqueta


def test_conferir_superfrete_token_recusado_e_config_vazia(app, monkeypatch):
    _conta(monkeypatch, app, urllib.error.HTTPError("x", 401, "nao", {}, None))
    r = app.test_cli_runner().invoke(args=["conferir-superfrete"])
    assert r.exit_code == 1 and "token recusado" in r.output
    app.config["LOJA_CEP"] = ""
    r = app.test_cli_runner().invoke(args=["conferir-superfrete"])
    assert r.exit_code == 1 and "[falta] LOJA_CEP" in r.output
