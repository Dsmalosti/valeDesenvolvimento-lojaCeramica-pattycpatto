"""[back-27-seguranca] Cada teste repete um ataque ou um descuido que antes funcionava."""
import re

import pytest
from flask import g

from app import create_app
from app.extensions import db
from app.models import Order, Product, User
from app.services.cart_service import CartService
from app.services.order_service import OrderService, OutOfStockError
from app.utils import limites
from config import ProductionConfig
from tests.test_frete import BOM

SENHA = "senha12345"


@pytest.fixture
def novo(app):
    """Outro navegador. O Flask-Login guarda a pessoa em g, que o teste divide entre todos: limpar a cada pedido."""
    app.before_request(lambda: [g.pop(x, None) for x in ("_login_user", "nonce")] and None)
    u = User(name="Ana Lima", email="ana@example.com")
    u.set_password(SENHA)
    db.session.add_all([u, Product(name="Prato", slug="prato", price_cents=4000, stock=5)])
    db.session.commit()
    return app.test_client


def entrar(c, senha=SENHA, email="ana@example.com", **mais):
    return c.post("/conta/entrar", data={"email": email, "password": senha}, **mais)


def dentro(c):
    return c.get("/conta/").status_code == 200


# ---------- Sacola ----------
def test_quantidade_negativa_nao_vira_desconto(novo):
    c = novo()
    c.post("/carrinho/adicionar/1", data={"quantity": 1})
    c.post("/carrinho/adicionar/2", data={"quantity": -2})
    c.post("/checkout/frete", data={"cep": "01310-100"})
    c.post("/checkout/", data=BOM)
    pedido = Order.query.one()
    assert all(i.quantity > 0 for i in pedido.items) and pedido.total_cents - pedido.shipping_cents == 8900 + 4000


def test_sacola_antiga_com_numero_negativo(novo, app):
    c = novo()
    with c.session_transaction() as s:
        s["cart"] = {"1": 1, "2": -2}
    assert "Prato" not in c.get("/carrinho/").get_data(as_text=True)
    with pytest.raises(OutOfStockError):
        OrderService().conferir_estoque([(db.session.get(Product, 2), -2)])


@pytest.mark.parametrize("valor", ["abc", "", "1.5", "99999999999999999999"])
def test_quantidade_estranha_nao_da_erro(novo, valor):
    c = novo()
    for acao in ("adicionar", "atualizar"):
        assert c.post(f"/carrinho/{acao}/1", data={"quantity": valor}).status_code == 302
    assert c.get("/carrinho/").status_code == 200


# ---------- Sair e sessões ----------
def test_sair_so_por_botao(novo):
    c = novo()
    entrar(c)
    assert c.get("/conta/sair").status_code == 405 and dentro(c)
    assert 'method="post" action="/conta/sair"' in c.get("/conta/").get_data(as_text=True)
    assert c.post("/conta/sair").status_code == 302 and not dentro(c)
    assert c.post("/conta/sair").status_code == 302  # já estava fora: não dá erro


def test_outro_site_nao_consegue_tirar_a_pessoa_da_conta(novo, app):
    c = novo()
    entrar(c)
    app.config["WTF_CSRF_ENABLED"] = True
    r = c.post("/conta/sair")
    assert r.status_code == 400 and "Esta página venceu" in r.get_data(as_text=True) and dentro(c)
    codigo = re.search(r'name="csrf_token" value="([^"]+)"', c.get("/conta/").get_data(as_text=True)).group(1)
    assert c.post("/conta/sair", data={"csrf_token": codigo}).status_code == 302 and not dentro(c)


def test_trocar_a_senha_desconecta_os_outros_aparelhos(novo):
    celular, computador = novo(), novo()
    entrar(celular), entrar(computador)
    assert dentro(celular) and dentro(computador)
    User.query.filter_by(email="ana@example.com").one().set_password("senha-nova-123")
    db.session.commit()
    assert not dentro(celular) and not dentro(computador)
    entrar(celular, "senha-nova-123")
    assert dentro(celular)


@pytest.mark.parametrize("valor", ["1", "1.", "1.errada", "x.y", ""])
def test_sessao_antiga_ou_estranha_nao_entra(novo, valor):
    c = novo()
    with c.session_transaction() as s:
        s["_user_id"], s["_fresh"] = valor, True
    assert c.get("/admin/").status_code == 302


def test_entrar_depois_de_clicar_num_botao_nao_da_erro(novo):
    c = novo()
    r = c.post("/admin/produtos/1/desativar")
    assert "next=" in r.location
    assert entrar(c, email="admin@teste.com", query_string={"next": "/admin/produtos/1/desativar"}).location == "/admin/"


# ---------- Limites ----------
def test_senha_errada_tem_limite(novo, monkeypatch):
    c = novo()
    assert [entrar(c, "errada").status_code for _ in range(9)] == [200] * 8 + [429]
    assert entrar(c).status_code == 429  # nem a certa passa durante a espera
    assert entrar(novo(), email="admin@teste.com").status_code == 302  # a outra conta não é afetada
    agora = limites.time.time()
    monkeypatch.setattr(limites.time, "time", lambda: agora + 16 * 60)
    assert entrar(c).status_code == 302


def test_acertar_zera_a_conta(novo):
    for _ in range(3):
        c = novo()
        for _ in range(7):
            entrar(c, "errada")
        assert entrar(c).status_code == 302


def test_trocar_a_senha_libera_quem_estava_bloqueado(novo):
    from app.services.email_service import EmailService
    c = novo()
    for _ in range(9):
        entrar(c, "errada")
    link = "/conta/senha/" + EmailService().criar_token(User.query.filter_by(email="ana@example.com").one())
    c.post(link, data={"password": "senha-nova-123"})
    assert entrar(c, "senha-nova-123").status_code == 302


def test_muitas_contas_do_mesmo_endereco(novo):
    c = novo()
    for i in range(40):
        entrar(c, "errada", f"alguem{i}@example.com")
    assert entrar(c, "errada", "outra@example.com").status_code == 429
    assert entrar(novo(), environ_base={"REMOTE_ADDR": "10.0.0.9"}).status_code == 302


def test_cadastro_frete_e_pedidos_tem_limite(novo):
    c = novo()
    def cadastro(i):
        return novo().post("/conta/cadastro", data={"name": "Bia", "email": f"b{i}@example.com", "password": SENHA}).status_code
    assert [cadastro(i) for i in range(11)] == [302] * 10 + [429]
    # [back-30-correcoes-do-scan] antes: 21 pedidos da mesma pessoa. Agora ela só pode ter 3 sem pagar, então cada um é de alguém.
    from tests.test_scan import cpf, estoque
    estoque(50)
    pedidos, fretes = [], []
    for n in range(21):
        c = novo()
        c.post("/carrinho/adicionar/1", data={"quantity": 1})
        fretes.append(c.post("/checkout/frete", data={"cep": "01310-100"}).status_code)
        pedidos.append(c.post("/checkout/", data={**BOM, "cpf": cpf(n + 1)}).status_code)
    assert pedidos == [302] * 20 + [429] and Order.query.count() == 20
    fretes += [c.post("/checkout/frete", data={"cep": "01310-100"}).status_code for _ in range(40)]
    assert fretes == [200] * 60 + [429]


def test_esqueci_a_senha_para_de_mandar_sem_contar(novo, app):
    telas = {novo().post("/conta/esqueci", data={"email": "ana@example.com"}).status_code for _ in range(5)}
    assert telas == {200} and len(app.extensions["emails"]) == 3


def test_sem_saber_o_endereco_ninguem_bloqueia_a_loja(novo, app):
    app.config["SESSION_COOKIE_SECURE"], app.config["PROXIES"] = True, 0
    with app.test_request_context(environ_base={"REMOTE_ADDR": "10.0.0.1"}):
        assert limites.ip() is None and all(limites.tentar("x", limites.ip(), 1, 1) for _ in range(5))
        app.config["PROXIES"] = 1
        assert limites.ip() == "10.0.0.1"


# ---------- Páginas e configuração ----------
@pytest.mark.parametrize("url", ["/", "/loja", "/conta/entrar", "/carrinho/", "/nao-existe"])
def test_cabecalhos(novo, url):
    r = novo().get(url)
    csp = r.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in csp and "script-src 'self'" in csp and r.headers["X-Content-Type-Options"] == "nosniff"
    html = r.get_data(as_text=True)
    for codigo in re.findall(r"<script(?![^>]*src=)([^>]*)>", html):  # script na página só com a senha de uso único
        assert re.search(r'nonce="([^"]+)"', codigo).group(1) in csp
    assert "Strict-Transport-Security" not in r.headers  # no computador não tem https


def test_nonce_muda_e_painel_nao_fica_guardado(novo):
    c = novo()
    entrar(c, email="admin@teste.com")
    a, b = (c.get("/").headers["Content-Security-Policy"] for _ in range(2))
    assert a != b and c.get("/admin/pedidos").headers["Cache-Control"] == "no-store"


def test_trocar_a_senha_funciona_com_https(novo, app):
    from app.services.email_service import EmailService
    app.config["WTF_CSRF_ENABLED"] = True
    c, site = novo(), "https://loja.example.com"
    link = "/conta/senha/" + EmailService().criar_token(User.query.filter_by(email="ana@example.com").one())
    r = c.get(link, base_url=site)
    assert r.headers["Referrer-Policy"] == "same-origin"  # com "no-referrer", o navegador não manda a origem e o envio é recusado
    codigo = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', r.get_data(as_text=True)).group(1)
    dados = {"csrf_token": codigo, "password": "senha-nova-123"}
    assert c.post(link, base_url=site, data=dados).status_code == 400
    assert c.post(link, base_url=site, data=dados, headers={"Referer": site + link}).status_code == 302


def test_site_de_verdade_nao_sobe_com_a_chave_publica(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "dev-inseguro")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "chave-so-do-teste")
    monkeypatch.setattr(ProductionConfig, "PROXIES", 1)  # [back-30-correcoes-do-scan] agora é obrigatória
    r = create_app("production").test_client().get("/static/css/style.css")
    assert r.headers["Strict-Transport-Security"] == "max-age=31536000"
