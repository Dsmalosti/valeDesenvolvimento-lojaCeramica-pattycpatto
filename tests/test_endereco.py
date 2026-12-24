"""[back-16-endereco-e-previa] Endereço em campos separados e peças com foto no checkout."""
import pytest

from app.extensions import db
from app.models import Order

BOM = {"name": "Ana Lima", "email": "ana@example.com", "cpf": "529.982.247-25", "phone": "(11) 98765-4321", "shipping": "1", 
       "cep": "01310100", "street": "Avenida  Paulista ",
       "number": "1000", "complement": "Apto 12", "district": "Bela Vista", "city": "São Paulo", "state": "SP"}


@pytest.fixture
def sacola(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 2})
    client.post("/checkout/frete", data={"cep": "01310-100"})  # [back-17]
    return client


def test_endereco_vai_pronto_para_a_etiqueta(sacola, app):
    assert sacola.post("/checkout/", data=BOM).status_code == 302
    with app.app_context():
        assert db.session.get(Order, 1).shipping_address == (
            "Avenida Paulista, 1000, Apto 12\nBela Vista\nSão Paulo - SP\nCEP 01310-100")


def test_complemento_e_opcional(sacola, app):
    assert sacola.post("/checkout/", data={**BOM, "complement": " "}).status_code == 302
    with app.app_context():
        assert db.session.get(Order, 1).shipping_address.startswith("Avenida Paulista, 1000\n")


@pytest.mark.parametrize("campo, valor, aviso", [
    ("cep", "0131010", "O CEP tem 8 números."),
    ("number", "", "Sem número? Escreva s/n."),
    ("street", "   ", "Preencha este campo."),
    ("city", "", "Preencha este campo."),
    ("state", "", "Escolha o estado."),
    ("state", "XX", "Not a valid choice"),
])
def test_sem_um_pedaco_nao_cria_pedido(sacola, app, campo, valor, aviso):
    html = sacola.post("/checkout/", data={**BOM, campo: valor}).get_data(as_text=True)
    assert 'aria-invalid="true"' in html
    if campo != "state" or not valor:
        assert aviso in html
    assert "Bela Vista" in html  # o que ela já digitou continua na tela
    with app.app_context():
        assert Order.query.count() == 0


def test_pedido_mostra_foto_e_link_da_peca(sacola):
    html = sacola.get("/checkout/").get_data(as_text=True)
    linha = html[html.index('class="resumo__peca"'):]
    assert 'href="/produto/vaso-azul"' in linha or "/vaso-azul" in linha[:200]
    assert "<img" in linha[:400] and "2 unidades" in linha
