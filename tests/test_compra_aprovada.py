"""[back-18-compra-aprovada] Tela de compra aprovada e quem pode ver os dados do pedido."""
import pytest

from app.extensions import db
from app.models import Order, OrderStatus
from tests.test_frete import BOM


@pytest.fixture
def comprou(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    client.post("/checkout/frete", data={"cep": "01310-100"})
    return client, client.post("/checkout/", data=BOM).location


def test_aguardando_confere_sozinha_e_aprovada_comemora(comprou):
    client, pagar = comprou
    html = client.get("/checkout/pedido/1").get_data(as_text=True)
    assert "data-aguarda" in html and "data-aprovado" not in html
    html = client.post(pagar, follow_redirects=True).get_data(as_text=True)
    assert "data-aprovado" in html and "data-aguarda" not in html
    assert "Compra aprovada" in html and "Obrigada, Ana!" in html and "Vaso Azul" in html
    assert "R$ 120,18" in html and "SEDEX" in html
    # [back-26-area-da-cliente] antes: a palavra "e-mail" não podia aparecer, porque a loja não mandava nenhum.
    # Agora a tela cita o e-mail da compra no convite para criar a conta; o que não pode é prometer aviso com o envio desligado.
    pagina = html.split("data-aprovado")[1].split("<footer")[0]
    assert "Crie uma conta" in pagina and "por e-mail" not in pagina and "no seu e-mail" not in pagina


def test_outra_pessoa_nao_ve_os_dados(comprou, app):
    client, pagar = comprou
    outra = app.test_client()
    for situacao in OrderStatus:
        db.session.get(Order, 1).status = situacao
        db.session.commit()
        resposta = outra.get("/checkout/pedido/1")
        html = resposta.get_data(as_text=True)
        assert resposta.status_code == 200 and "edido 1" in html
        assert "Obrigada, Ana" not in html and "Vaso Azul" not in html and "R$ 120,18" not in html and "SEDEX" not in html


def test_patricia_logada_ve(comprou, app):
    painel = app.test_client()
    painel.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    assert "R$ 120,18" in painel.get("/checkout/pedido/1").get_data(as_text=True)
