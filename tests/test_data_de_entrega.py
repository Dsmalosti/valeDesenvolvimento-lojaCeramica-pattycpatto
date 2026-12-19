"""[back-19-data-de-entrega] Dia previsto de chegada, e o frete só no checkout."""
from datetime import date, datetime

import pytest

from app.extensions import db
from app.models import Order
from app.utils import filters, prazos
from tests.test_frete import BOM, cotar


@pytest.mark.parametrize("inicio, dias, fim", [
    (date(2026, 12, 21), 1, date(2026, 12, 22)),
    (date(2026, 12, 18), 1, date(2026, 12, 21)),   # sexta: pula o fim de semana
    (date(2026, 12, 24), 1, date(2026, 12, 28)),   # pula o Natal
    (date(2026, 12, 31), 1, date(2027, 1, 4)),     # vira o ano
    (date(2027, 2, 5), 1, date(2027, 2, 10)),      # pula o Carnaval
    (date(2027, 3, 25), 1, date(2027, 3, 29)),     # pula a Sexta-feira Santa
    (date(2026, 12, 21), 0, date(2026, 12, 21)),
])
def test_conta_so_dias_uteis(inicio, dias, fim):
    assert prazos.somar_dias_uteis(inicio, dias) == fim


def test_pascoa():
    assert [prazos.pascoa(a) for a in (2025, 2026, 2027, 2038)] == [
        date(2025, 4, 20), date(2026, 4, 5), date(2027, 3, 28), date(2038, 4, 25)]


def test_a_noite_ainda_e_hoje_em_brasilia():
    assert prazos.dia_em_brasilia(datetime(2026, 12, 22, 1, 30)) == date(2026, 12, 21)


@pytest.fixture
def segunda(monkeypatch):
    """Finge que hoje é segunda, 14/12/2026."""
    original = prazos.dia_em_brasilia
    monkeypatch.setattr(filters, "dia_em_brasilia", lambda q=None: original(q) if q else date(2026, 12, 14))


def test_checkout_mostra_o_dia_de_chegada(client, segunda):
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    html = cotar(client)  # PAC: 3 para postar + 6 dos Correios; SEDEX: 3 + 2
    assert "Chega até sexta, 25/dez" not in html  # Natal não conta
    assert "Chega até segunda, 28/dez" in html and "Chega até segunda, 21/dez" in html
    assert "R$ 18,90" in html


def test_pedido_e_painel_contam_do_dia_da_compra(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    cotar(client)
    pagar = client.post("/checkout/", data=BOM).location
    db.session.get(Order, 1).created_at = datetime(2026, 12, 14, 15, 0)
    db.session.commit()
    html = client.post(pagar, follow_redirects=True).get_data(as_text=True)
    assert "Chega até segunda, 21/dez" in html
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    html = client.get("/admin/pedidos/1").get_data(as_text=True)
    assert "Poste até quinta, 17/dez" in html and "receber até segunda, 21/dez" in html


def test_sacola_nao_pede_cep(client):
    client.post("/carrinho/adicionar/1", data={"quantity": 1})
    html = client.get("/carrinho/").get_data(as_text=True)
    assert "Calcular" not in html and 'name="cep"' not in html
    assert "A entrega entra no próximo passo" in html and "Desconto" not in html
