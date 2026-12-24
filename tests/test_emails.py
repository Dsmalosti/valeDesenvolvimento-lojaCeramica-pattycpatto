"""[back-25-emails] Os cinco e-mails e a troca de senha. Nada aqui usa a internet nem manda e-mail de verdade."""
import io
import json
import re
import urllib.error

import pytest

from app.extensions import db
from app.models import Order, OrderStatus, User
from app.services import email_service
from app.services.email_service import EmailService
from app.services.label_service import LabelService
from app.services.order_service import OrderService
from tests.test_frete import BOM


@pytest.fixture
def caixa(app):
    app.config["BASE_URL"] = "https://loja.example.com"
    return app.extensions.setdefault("emails", [])


def comprar(c, pagar=True):
    c.post("/carrinho/adicionar/1", data={"quantity": 1})
    c.post("/checkout/frete", data={"cep": "01310-100"})
    c.post("/checkout/", data=BOM)
    o = Order.query.order_by(Order.id.desc()).first()
    if pagar:
        for _ in range(2):  # o aviso repetido não pode mandar outro e-mail
            c.post("/pagamentos/webhook", json={"external_id": o.payments[0].external_id, "status": "approved"})
    return db.session.get(Order, o.id)


def admin(c):
    c.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})


# ---------- Pedido ----------
def test_pago_avisa_a_cliente_e_a_patricia_uma_vez(client, caixa):
    o = comprar(client, pagar=False)
    assert caixa == []
    client.post("/pagamentos/webhook", json={"external_id": o.payments[0].external_id, "status": "approved"})
    client.post("/pagamentos/webhook", json={"external_id": o.payments[0].external_id, "status": "approved"})
    assert db.session.get(Order, o.id).status == OrderStatus.PAID
    assert [m["to"] for m in caixa] == [[BOM["email"]], ["patricia@example.com"]]
    cliente, patricia = (m["html"] for m in caixa)
    assert "Vaso Azul" in cliente and "https://loja.example.com/checkout/pedido/1" in cliente and "<br>" in cliente
    assert "https://loja.example.com/admin/pedidos/1" in patricia
    for html in (cliente, patricia):
        assert o.customer_cpf not in re.sub(r"\D", "", html)
    rua = o.shipping_address.splitlines()[0]
    assert rua in cliente and rua not in patricia and caixa[0]["reply_to"] == "patricia@example.com"


def test_enviado_pelo_painel_avisa_e_o_codigo_vai_depois(client, caixa):
    o = comprar(client)
    caixa.clear()
    assert OrderService().update_status(o, OrderStatus.SHIPPED) and "Assim que o código" in caixa[-1]["html"]
    assert LabelService().salvar_rastreio(o, "aa123456789br") and "AA123456789BR" in caixa[-1]["html"]
    assert not LabelService().salvar_rastreio(o, "AA123456789BR")  # igual: não repete
    assert not LabelService().salvar_rastreio(o, "")
    assert len(caixa) == 2


def test_codigo_antes_do_envio_vai_num_email_so(client, caixa):
    o = comprar(client)
    caixa.clear()
    assert not LabelService().salvar_rastreio(o, "AA123456789BR") and caixa == []
    OrderService().update_status(o, OrderStatus.SHIPPED)
    assert len(caixa) == 1 and "AA123456789BR" in caixa[0]["html"]


def test_corrigir_a_situacao_nao_manda_de_novo(client, caixa):
    o = comprar(client)
    OrderService().update_status(o, OrderStatus.SHIPPED)
    caixa.clear()
    for s in (OrderStatus.SHIPPED, OrderStatus.PAID, OrderStatus.CANCELLED, OrderStatus.PAID, OrderStatus.DELIVERED, OrderStatus.SHIPPED):
        OrderService().update_status(o, s)
    assert caixa == []


def test_postado_pela_superfrete_avisa_uma_vez(client, caixa, monkeypatch):
    o = comprar(client)
    LabelService().criar(o.id)
    caixa.clear()
    monkeypatch.setattr(LabelService, "is_demo", False)
    monkeypatch.setattr(LabelService, "_pedir", lambda *a: {"status": "posted", "tracking": "BR987654321BR"})
    LabelService().atualizar(o), LabelService().atualizar(o)
    assert len(caixa) == 1 and "BR987654321BR" in caixa[0]["html"]


def test_botao_de_reenviar_no_painel(client, caixa):
    comprar(client)
    caixa.clear()
    assert client.post("/admin/pedidos/1/email").status_code in (302, 403) and caixa == []
    admin(client)
    assert "Mandar a confirmação de novo" in client.get("/admin/pedidos/1").get_data(as_text=True)
    client.post("/admin/pedidos/1/email")
    assert len(caixa) == 1 and "Pagamento confirmado" in caixa[0]["subject"]
    client.post("/admin/pedidos/1", data={"status": "shipped"})
    assert "A cliente foi avisada por e-mail" in client.get("/admin/pedidos/1").get_data(as_text=True)


# ---------- Conta e senha ----------
def test_conta_criada_sem_propaganda_no_nome(client, caixa):
    client.post("/conta/cadastro", data={"name": "Ganhe www.golpe.com <b>agora</b>", "email": "ana@example.com", "password": "senha-boa-1"})
    assert caixa[0]["to"] == ["ana@example.com"] and "golpe" not in caixa[0]["html"]


@pytest.mark.parametrize("nome,sai", [("Ana Lima", "Ana"), ("José", "José"), ("www.golpe.com", ""), ("", ""), ("R$100 já", ""), ("x" * 40, "")])
def test_primeiro_nome(nome, sai):
    assert EmailService.primeiro_nome(nome) == sai


def pedir_link(c, caixa, email="admin@teste.com", **mais):
    c.post("/conta/esqueci", data={"email": email}, **mais)
    return re.search(r'href="(https://loja\.example\.com)(/conta/senha/[^"]+)"', caixa[-1]["html"])


def test_trocar_a_senha_funciona_uma_vez(client, caixa):
    achado = pedir_link(client, caixa, headers={"Host": "site-falso.example"})  # o endereço forjado não entra no link
    link = achado.group(2)
    pagina = client.get(link)
    assert pagina.status_code == 200 and pagina.headers["Referrer-Policy"] == "same-origin"
    assert client.post(link, data={"password": "curta"}).status_code == 200
    assert client.post(link, data={"password": "senha-nova-123"}).location.endswith("/conta/entrar")
    assert User.query.filter_by(email="admin@teste.com").first().check_password("senha-nova-123")
    assert client.post(link, data={"password": "outra-senha-123"}).location.endswith("/conta/esqueci")
    assert User.query.filter_by(email="admin@teste.com").first().check_password("senha-nova-123")


def test_link_vencido_ou_mexido(client, caixa, monkeypatch):
    link = pedir_link(client, caixa).group(2)
    assert client.get(link[:-3] + "abc").status_code == 302
    assert client.get("/conta/senha/qualquer").status_code == 302
    monkeypatch.setattr(email_service, "VALIDADE_SENHA", -1)
    assert client.get(link).status_code == 302


def test_nao_revela_quem_tem_conta(client, caixa):
    telas = [client.post("/conta/esqueci", data={"email": e}).get_data(as_text=True).replace(e, "X")
             for e in ("admin@teste.com", "ninguem@example.com")]
    assert telas[0] == telas[1] and len(caixa) == 1


# ---------- Resend ----------
@pytest.fixture
def resend(app, caixa, monkeypatch):
    app.config.update(EMAIL_PROVIDER="resend", RESEND_API_KEY="re_segredo", EMAIL_REMETENTE="pedidos@loja.example.com")
    chamadas = []

    def abrir(pedido, timeout):
        chamadas.append(pedido)
        if abrir.erro:
            raise abrir.erro
        return io.BytesIO(b'{"id": "1"}')
    abrir.erro = None
    abrir.chamadas = chamadas
    monkeypatch.setattr(email_service.urllib.request, "urlopen", abrir)
    return abrir


def test_envio_como_o_resend_pede(client, resend):
    comprar(client)
    p = resend.chamadas[0]
    corpo = json.loads(p.data)
    assert p.full_url == "https://api.resend.com/emails" and p.get_header("Authorization") == "Bearer re_segredo"
    assert p.get_header("User-agent") and p.get_header("Idempotency-key").startswith("pago-1-")
    assert corpo["from"] == "Patty C Patto <pedidos@loja.example.com>" and corpo["to"] == [BOM["email"]] and corpo["reply_to"]
    assert len(resend.chamadas) == 2


@pytest.mark.parametrize("erro", [TimeoutError(), urllib.error.HTTPError("u", 500, "x", {}, None), RuntimeError(BOM["email"])])
def test_email_que_falha_nao_derruba_a_venda(client, resend, caplog, erro):
    resend.erro = erro
    o = comprar(client)
    assert o.status == OrderStatus.PAID and o.items[0].product.stock == 2
    assert "E-mail: pago falhou" in caplog.text and BOM["email"] not in caplog.text and "re_segredo" not in caplog.text


def test_chave_repetida_conta_como_enviado(client, resend):
    resend.erro = urllib.error.HTTPError("u", 409, "x", {}, None)
    assert EmailService().conta_criada(User.query.first())


def test_sem_configurar_nao_promete_email(client, app, caixa):
    app.config.update(EMAIL_PROVIDER="resend", RESEND_API_KEY="")
    comprar(client)
    assert "A confirmação vai para" not in client.get("/checkout/pedido/1").get_data(as_text=True)
    html = client.get("/conta/esqueci").get_data(as_text=True)
    assert "Falar com a Patricia" in html and "Mandar o link" not in html and caixa == []


def test_comando_confere_sem_mostrar_a_chave(app, resend):
    app.config["LOJA_EMAIL"] = "dona@example.com"
    r = app.test_cli_runner().invoke(args=["conferir-email"])
    assert r.exit_code == 0 and "re_segredo" not in r.output and resend.chamadas == []
    r = app.test_cli_runner().invoke(args=["conferir-email", "--para", "eu@example.com"])
    assert r.exit_code == 0 and len(resend.chamadas) == 1
