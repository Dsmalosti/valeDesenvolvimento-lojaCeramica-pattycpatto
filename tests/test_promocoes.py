# [back-12-promocoes] Promoções: preço que a cliente paga, datas, painel e página da loja.
from datetime import date, datetime, timedelta, timezone

import pytest

from app.extensions import db
from app.models import Order, Product, Promotion
from app.services.order_service import OrderService
from app.utils import datas
from app.utils.datas import hoje


@pytest.fixture
def painel(client):
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    return client


def vaso() -> Product:
    return Product.query.filter_by(slug="vaso-azul").one()  # R$ 89,00, criado no conftest


def promocao(percent=20, de=0, ate=5, nome="Semana do Vaso", pecas=None) -> Promotion:
    promo = Promotion(name=nome, percent=percent, starts_on=hoje() + timedelta(days=de),
                      ends_on=hoje() + timedelta(days=ate), products=pecas if pecas is not None else [vaso()])
    db.session.add(promo)
    db.session.commit()
    return promo


def dados(**troca):
    base = {"name": "Semana do Vaso", "percent": "20", "starts_on": hoje().isoformat(),
            "ends_on": (hoje() + timedelta(days=5)).isoformat(), "product_ids": [str(vaso().id)]}
    return {**base, **troca}


# ---------- Preço ----------
def test_sem_promocao_vale_o_preco_cheio(app):
    assert vaso().promo is None and vaso().final_cents == 8900


@pytest.mark.parametrize("de, ate, status, preco", [
    (0, 0, "no-ar", 7120),        # só hoje
    (-3, 0, "no-ar", 7120),       # último dia ainda vale
    (1, 5, "agendada", 8900),
    (-5, -1, "encerrada", 8900),
])
def test_vale_so_entre_as_datas(app, de, ate, status, preco):
    assert promocao(de=de, ate=ate).status == status
    assert vaso().final_cents == preco


def test_duas_promocoes_vale_a_maior_sem_somar(app):
    promocao(percent=10, nome="Dez")
    promocao(percent=30, nome="Trinta")
    promocao(percent=50, nome="Futura", de=2)
    assert vaso().promo.name == "Trinta" and vaso().final_cents == 6230


def test_centavos_arredondam(app):
    peca = vaso()
    peca.price_cents = 4995
    promocao(percent=15)
    assert peca.final_cents == 4246  # 42,4575


def test_o_dia_vira_no_horario_de_sao_paulo(monkeypatch):
    class Relogio(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 20, 1, 30, tzinfo=timezone.utc)  # ainda são 22h30 do dia 19 em São Paulo
    monkeypatch.setattr(datas, "datetime", Relogio)
    assert hoje() == date(2026, 12, 19)


# ---------- Compra ----------
def test_sacola_e_pedido_cobram_o_preco_da_promocao(client):
    promocao()
    client.post(f"/carrinho/adicionar/{vaso().id}", data={"quantity": 2})
    assert "R$ 142,40" in client.get("/carrinho/").get_data(as_text=True)
    client.post("/checkout/frete", data={"cep": "11010-000"})
    client.post("/checkout/", data={"name": "Ana Lima", "cpf": "529.982.247-25", "phone": "(11) 98765-4321", "shipping": "1", "email": "ana@example.com", "cep": "11010-000", "street": "Rua A", "number": "1", "district": "Centro", "city": "Santos", "state": "SP"})
    pedido = Order.query.one()
    assert pedido.items_cents == 14240 and pedido.items[0].unit_price_cents == 7120
    assert pedido.payments[0].amount_cents == pedido.total_cents  # [back-17] antes: 14240 (sem o frete)


def test_pedido_antigo_nao_muda_quando_a_promocao_acaba(painel):
    promo = promocao()
    pedido = OrderService().create_from_cart([{"product": vaso(), "quantity": 1}],
                                             {"name": "Ana", "email": "ana@example.com", "address": "Rua A"})
    painel.post(f"/admin/promocoes/{promo.id}/excluir")
    assert Promotion.query.count() == 0
    assert vaso().final_cents == 8900                       # a peça continua, com o preço cheio
    assert db.session.get(Order, pedido.id).total_cents == 7120


# ---------- Loja ----------
def test_pagina_de_promocoes_mostra_so_o_que_esta_no_ar(client):
    assert "Nenhuma promoção no momento" in client.get("/promocoes").get_data(as_text=True)
    copo = Product(name="Copo Futuro", slug="copo-futuro", price_cents=5000, stock=1)
    sumida = Product(name="Peça Desativada", slug="sumida", price_cents=5000, stock=1, is_active=False)
    db.session.add_all([copo, sumida])
    promocao(pecas=[vaso(), sumida])
    promocao(nome="Mês que vem", de=3, pecas=[copo])
    html = client.get("/promocoes").get_data(as_text=True)
    assert "Semana do Vaso" in html and "Vaso Azul" in html and "R$ 71,20" in html and "R$ 89,00" in html
    assert "Copo Futuro" not in html and "Mês que vem" not in html and "Peça Desativada" not in html


def test_peca_em_duas_promocoes_aparece_uma_vez(client):
    promocao(percent=10, nome="Dez")
    promocao(percent=30, nome="Trinta")
    html = client.get("/promocoes").get_data(as_text=True)
    assert html.count('href="/produto/vaso-azul"') == 1 and "Dez" not in html


def test_preco_com_desconto_na_loja_e_na_peca(client):
    promocao()
    for url in ("/", "/loja", "/produto/vaso-azul"):
        assert "R$ 71,20" in client.get(url).get_data(as_text=True), url


# ---------- Painel ----------
def test_criar_editar_e_listar(painel):
    r = painel.post("/admin/promocoes/nova", data=dados(name="  Semana   do Vaso "), follow_redirects=True)
    assert "está no ar" in r.get_data(as_text=True)
    promo = Promotion.query.one()
    assert (promo.name, promo.percent, promo.products) == ("Semana do Vaso", 20, [vaso()])
    assert "checked" in painel.get(f"/admin/promocoes/{promo.id}").get_data(as_text=True)
    painel.post(f"/admin/promocoes/{promo.id}", data=dados(percent="35"))
    assert Promotion.query.one().percent == 35
    assert "35%" in painel.get("/admin/promocoes").get_data(as_text=True)


@pytest.mark.parametrize("troca, aviso", [
    ({"name": "  "}, "Dê um nome"),
    ({"percent": "0"}, "Informe o desconto"),
    ({"percent": "91"}, "vai de 1 a 90"),
    ({"percent": "abc"}, "Informe o desconto"),
    ({"product_ids": []}, "Marque pelo menos uma peça"),
    ({"ends_on": ""}, "Escolha o último dia"),
    ({"ends_on": "2020-01-01"}, "não pode ser antes"),
    ({"product_ids": ["9999"]}, "erro"),
])
def test_dados_errados_avisam_e_nao_salvam(painel, troca, aviso):
    r = painel.post("/admin/promocoes/nova", data=dados(**troca))
    assert r.status_code == 200 and aviso in r.get_data(as_text=True)
    assert Promotion.query.count() == 0


def test_editar_nao_perde_peca_desativada(painel):
    promo = promocao()
    vaso().is_active = False
    db.session.commit()
    assert "(desativada)" in painel.get(f"/admin/promocoes/{promo.id}").get_data(as_text=True)


def test_so_admin_mexe_em_promocao(client):
    promo = promocao()
    for url in ("/admin/promocoes", "/admin/promocoes/nova", f"/admin/promocoes/{promo.id}"):
        assert client.get(url).status_code == 302, url
    assert client.post("/admin/promocoes/nova", data=dados()).status_code == 302
    assert client.post(f"/admin/promocoes/{promo.id}/excluir").status_code == 302
    assert Promotion.query.count() == 1


def test_excluir_so_por_post(painel):
    assert painel.get(f"/admin/promocoes/{promocao().id}/excluir").status_code == 405
