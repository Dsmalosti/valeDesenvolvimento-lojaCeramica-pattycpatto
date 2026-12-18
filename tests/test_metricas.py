# [back-08-metricas-painel] Números da tela "Vendas" do painel.
from datetime import datetime, timedelta, timezone

import pytest

from app.extensions import db
from app.models import Category, Order, OrderItem, OrderStatus, Payment, PaymentStatus, Product
from app.services.metrics_service import MetricsService

# "Agora" fixo, em UTC, como o banco guarda: 18/12/2026, 12h em São Paulo.
AGORA = datetime(2026, 12, 18, 15, 0)


@pytest.fixture
def loja(app):
    """Esvazia o exemplo do conftest e devolve um jeito curto de criar peça e pedido."""
    Product.query.delete()
    db.session.commit()

    class Loja:
        def peca(self, nome, preco=1000, estoque=5, dias=0, categoria=None, ativa=True):
            p = Product(name=nome, slug=nome.lower(), price_cents=preco, stock=estoque, is_active=ativa,
                        category=categoria, created_at=AGORA - timedelta(days=dias))
            db.session.add(p)
            db.session.commit()
            return p

        def pedido(self, peca, quando, qtd=1, status=OrderStatus.PAID, email="ana@exemplo.com", nome="Ana"):
            o = Order(customer_name=nome, customer_email=email, shipping_address="Rua A", status=status,
                      total_cents=peca.price_cents * qtd, created_at=quando)
            o.items.append(OrderItem(product=peca, product_name=peca.name,
                                     unit_price_cents=peca.price_cents, quantity=qtd))
            db.session.add(o)
            db.session.commit()
            return o

    return Loja()


def metricas():
    return MetricsService(agora=AGORA)


def test_loja_sem_vendas_nao_quebra(loja):
    m = metricas().resumo()
    assert m["mes"]["total_cents"] == 0 and m["mes"]["medio_cents"] is None
    assert m["mais_vendidas"] == [] and m["categorias"] == [] and m["voltaram"] == []


def test_so_pedido_pago_conta_como_venda(loja):
    p = loja.peca("Vaso")
    for status in OrderStatus:
        loja.pedido(p, AGORA - timedelta(days=1), status=status)
    m = metricas().mes()
    assert m["pedidos"] == 3  # pago, enviado e entregue; nem pendente, nem cancelado
    assert m["total_cents"] == 3000 and m["medio_cents"] == 1000


def test_pagamento_devolvido_nao_conta(loja):
    o = loja.pedido(loja.peca("Vaso"), AGORA)
    db.session.add(Payment(order=o, provider="fake", status=PaymentStatus.REFUNDED, amount_cents=1000))
    db.session.commit()
    assert metricas().mes()["pedidos"] == 0


def test_mes_vira_a_meia_noite_de_sao_paulo(loja):
    p = loja.peca("Vaso")
    loja.pedido(p, datetime(2026, 12, 1, 2, 59))  # 30/11 às 23h59 em São Paulo
    loja.pedido(p, datetime(2026, 12, 1, 3, 0), qtd=2)  # 01/12 à meia-noite
    m = metricas().mes()
    assert m["nome"] == "dezembro" and m["total_cents"] == 2000


def test_compara_com_o_mesmo_trecho_do_mes_anterior(loja):
    p = loja.peca("Vaso")
    loja.pedido(p, datetime(2026, 11, 18, 14, 0))
    loja.pedido(p, datetime(2026, 11, 25, 14, 0))  # depois do dia 18: fora da comparação
    m = metricas().mes()
    assert m["anterior_nome"] == "novembro" and m["anterior_cents"] == 1000 and m["dia"] == 18


def test_comparacao_em_mes_mais_curto(loja):
    # 31 de março: o trecho de fevereiro não pode entrar em março.
    p = loja.peca("Vaso")
    loja.pedido(p, datetime(2027, 3, 1, 12, 0))
    m = MetricsService(agora=datetime(2027, 3, 31, 15, 0)).mes()
    assert m["anterior_cents"] == 0 and m["total_cents"] == 1000


def test_janeiro_compara_com_dezembro(loja):
    loja.pedido(loja.peca("Vaso"), datetime(2026, 12, 5, 15, 0))
    m = MetricsService(agora=datetime(2027, 1, 10, 15, 0)).mes()
    assert m["anterior_nome"] == "dezembro" and m["anterior_cents"] == 1000


def test_mais_vendidas_por_quantidade(loja):
    a, b = loja.peca("Caro", preco=9000), loja.peca("Barato", estoque=0)
    loja.pedido(a, AGORA - timedelta(days=2))
    loja.pedido(b, AGORA - timedelta(days=3), qtd=3)
    loja.pedido(a, AGORA - timedelta(days=100), qtd=50)  # fora dos 90 dias
    lista = metricas().mais_vendidas()
    assert [(i["peca"].name, i["qtd"], i["total_cents"]) for i in lista] == [("Barato", 3, 3000), ("Caro", 1, 9000)]


def test_pecas_paradas(loja):
    parada = loja.peca("Parada", dias=70)
    loja.peca("Nova", dias=10)
    loja.peca("Esgotada", dias=90, estoque=0)
    loja.peca("Fora do ar", dias=90, ativa=False)
    vendeu = loja.peca("Vendeu", dias=90)
    loja.pedido(vendeu, AGORA - timedelta(days=5))
    antiga = loja.peca("Antiga", dias=200)
    loja.pedido(antiga, AGORA - timedelta(days=80))
    loja.pedido(parada, AGORA - timedelta(days=1), status=OrderStatus.PENDING)  # não pago não é venda
    m = metricas().paradas()
    assert [(i["peca"].name, i["dias"], i["ja_vendeu"]) for i in m] == [("Antiga", 80, True), ("Parada", 70, False)]


def test_divisao_por_categoria(loja):
    joias = Category(name="Biojoias", slug="biojoias")
    loja.pedido(loja.peca("Brinco", preco=3000, categoria=joias), AGORA)
    loja.pedido(loja.peca("Copo"), AGORA)
    c = metricas().categorias()
    assert [(i["nome"], i["total_cents"], i["parte"]) for i in c] == [("Biojoias", 3000, 75), ("Sem categoria", 1000, 25)]


def test_nao_pagos_um_por_cliente_e_sem_quem_ja_comprou(loja):
    p = loja.peca("Vaso")
    antes = AGORA - timedelta(days=2)
    loja.pedido(p, antes, status=OrderStatus.PENDING, email="bia@exemplo.com", nome="Bia")
    ultimo = loja.pedido(p, AGORA - timedelta(days=1), qtd=2, status=OrderStatus.PENDING,
                         email="Bia@exemplo.com", nome="Bia")
    # Ana tentou, não concluiu e depois comprou: não é para chamar.
    loja.pedido(p, antes, status=OrderStatus.PENDING)
    loja.pedido(p, AGORA - timedelta(days=1))
    # Caio desistiu há mais de 30 dias; Davi acabou de sair do checkout (ainda pode estar pagando).
    loja.pedido(p, AGORA - timedelta(days=40), status=OrderStatus.PENDING, email="caio@exemplo.com")
    loja.pedido(p, AGORA - timedelta(minutes=10), status=OrderStatus.PENDING, email="davi@exemplo.com")
    m = metricas().nao_pagos()
    assert [o.id for o in m["pedidos"]] == [ultimo.id] and m["total_cents"] == 2000


def test_clientes_que_voltaram(loja):
    p = loja.peca("Vaso")
    loja.pedido(p, AGORA - timedelta(days=50))
    loja.pedido(p, AGORA, email="ANA@exemplo.com")
    loja.pedido(p, AGORA, email="bia@exemplo.com", nome="Bia")
    v = metricas().voltaram()
    assert [(c["nome"], c["pedidos"], c["total_cents"]) for c in v] == [("Ana", 2, 2000)]


def test_tela_de_vendas_so_para_admin(client, app):
    assert client.get("/admin/vendas").status_code == 302
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    r = client.get("/admin/vendas")
    assert r.status_code == 200 and "Vendas" in r.get_data(as_text=True)


def test_tela_de_vendas_com_dados(client, loja):
    p = loja.peca("Vaso Lua")
    loja.pedido(p, datetime.now(timezone.utc))
    loja.pedido(p, datetime.now(timezone.utc) - timedelta(days=1), status=OrderStatus.PENDING, email="bia@exemplo.com", nome="Bia")
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    html = client.get("/admin/vendas").get_data(as_text=True)
    assert "Vaso Lua" in html and "R$ 10,00" in html and "Bia" in html
