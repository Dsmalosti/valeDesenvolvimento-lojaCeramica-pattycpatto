"""[back-01-base-vitrine] Testes das páginas novas da vitrine e do painel."""
from app.extensions import db
from app.models import Category, Order, Product
from app.utils.filters import status_pedido


def entrar_admin(client):
    return client.post(
        "/conta/entrar",
        data={"email": "admin@teste.com", "password": "senha12345"},
        follow_redirects=True,
    )


def test_paginas_publicas_abrem(client):
    for url in ["/", "/loja", "/sobre", "/produto/vaso-azul", "/carrinho/", "/conta/entrar", "/conta/cadastro"]:
        resp = client.get(url, follow_redirects=True)
        assert resp.status_code == 200, url


def test_loja_filtra_por_categoria_e_busca(app, client):
    with app.app_context():
        joias = Category(name="Biojoias", slug="biojoias")
        db.session.add(joias)
        db.session.flush()
        db.session.add(Product(name="Brinco Folha", slug="brinco-folha", price_cents=7900, stock=2, category_id=joias.id))
        db.session.commit()

    so_joias = client.get("/loja?categoria=biojoias").get_data(as_text=True)
    assert "Brinco Folha" in so_joias
    assert "Vaso Azul" not in so_joias

    busca = client.get("/loja?q=vaso").get_data(as_text=True)
    assert "Vaso Azul" in busca
    assert "Brinco Folha" not in busca


def test_contato_da_loja_aparece_no_rodape(client):
    html = client.get("/").get_data(as_text=True)
    assert "wa.me/5511987827888" in html
    assert "instagram.com/ceramicapattycpatto" in html


def test_login_mostra_erro_em_portugues(client):
    html = client.post("/conta/entrar", data={"email": "sem-arroba", "password": "x"}).get_data(as_text=True)
    assert "Confira o e-mail" in html
    assert "Invalid email" not in html


def test_painel_exige_admin(client):
    resp = client.get("/admin/")
    assert resp.status_code in (302, 401, 403)


def test_painel_abre_para_admin(client):
    entrar_admin(client)
    for url in ["/admin/", "/admin/produtos", "/admin/produtos/novo", "/admin/pedidos", "/admin/categorias"]:
        resp = client.get(url)
        assert resp.status_code == 200, url


def test_status_pedido_em_portugues():
    assert status_pedido("paid") == "Pago, a preparar"
    assert status_pedido("pending") == "Aguardando pagamento"
    assert status_pedido("desconhecido") == "desconhecido"


def test_seed_demo_cria_pecas_e_pedidos(app, monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    app.config["UPLOAD_FOLDER"] = str(tmp_path)
    runner = app.test_cli_runner()
    result = runner.invoke(args=["seed-demo", "--admin-email", "demo@example.com", "--admin-password", "senha-demo-123"])
    assert result.exit_code == 0, result.output
    with app.app_context():
        assert Product.query.count() >= 13
        assert Category.query.filter_by(slug="biojoias").first() is not None
        assert Order.query.count() >= 3


def test_seed_demo_recusa_producao(app, monkeypatch):
    monkeypatch.setenv("FLASK_ENV", "production")
    result = app.test_cli_runner().invoke(args=["seed-demo", "--admin-email", "x@example.com", "--admin-password", "y"])
    assert "desenvolvimento" in result.output
