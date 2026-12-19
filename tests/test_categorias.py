# [back-10-categorias] Criar, renomear e excluir categorias, e o que o comprador vê.
import pytest

from app.extensions import db
from app.models import Category, Product


@pytest.fixture
def painel(client):
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    return client


def criar(nome_cat, slug_cat, **peca):
    cat = Category(name=nome_cat, slug=slug_cat)
    db.session.add(cat)
    if peca:
        db.session.add(Product(price_cents=1000, stock=1, category=cat, **peca))
    db.session.commit()
    return cat.id


def test_categoria_nova_aparece_no_site_inteiro(painel):
    painel.post("/admin/categorias", data={"name": "  Decoração "})
    cat = Category.query.one()
    assert (cat.name, cat.slug) == ("Decoração", "decoracao")
    for url in ("/", "/loja", "/sobre"):  # menu e rodapé; na loja, também a aba
        assert "/loja?categoria=decoracao" in painel.get(url).get_data(as_text=True), url
    assert "chegam em breve" in painel.get("/loja?categoria=decoracao").get_data(as_text=True)


def test_nome_repetido_avisa_em_vez_de_quebrar(painel):
    criar("Água", "agua")
    r = painel.post("/admin/categorias", data={"name": "ÁGUA"})
    assert r.status_code == 200 and "Já existe uma categoria" in r.get_data(as_text=True)
    assert Category.query.count() == 1


@pytest.mark.parametrize("nome", ["", "   ", "!!!", "x" * 81])
def test_nome_invalido(painel, nome):
    assert painel.post("/admin/categorias", data={"name": nome}).status_code == 200
    assert Category.query.count() == 0


def test_renomear_mantem_o_endereco(painel):
    cid = criar("Utilitarios", "utilitarios", name="Copo", slug="copo")
    painel.post(f"/admin/categorias/{cid}", data={"name": "Para a mesa"})
    html = painel.get("/loja?categoria=utilitarios").get_data(as_text=True)
    assert "Para a mesa" in html and "Copo" in html
    # O nome antigo ficou livre: a nova categoria ganha outro endereço.
    painel.post("/admin/categorias", data={"name": "Utilitarios"})
    assert Category.query.filter_by(name="Utilitarios").one().slug == "utilitarios-2"


def test_renomear_para_nome_de_outra_nao_pode(painel):
    criar("Biojoias", "biojoias")
    cid = criar("Vasos", "vasos")
    r = painel.post(f"/admin/categorias/{cid}", data={"name": "biojoias"})
    assert "Já existe uma categoria" in r.get_data(as_text=True)
    assert db.session.get(Category, cid).name == "Vasos"


def test_excluir_passa_as_pecas_para_outra(painel):
    cid = criar("Vasos", "vasos", name="Vaso Lua", slug="vaso-lua")
    destino = criar("Casa", "casa")
    painel.post(f"/admin/categorias/{cid}/excluir", data={"destino": destino})
    assert db.session.get(Category, cid) is None
    assert Product.query.filter_by(slug="vaso-lua").one().category_id == destino


def test_excluir_sem_destino_deixa_a_peca_na_loja(painel):
    cid = criar("Vasos", "vasos", name="Vaso Lua", slug="vaso-lua")
    painel.post(f"/admin/categorias/{cid}/excluir", data={"destino": 0})
    assert Category.query.count() == 0
    assert "Vaso Lua" in painel.get("/loja").get_data(as_text=True)
    assert painel.get("/produto/vaso-lua").status_code == 200
    r = painel.get("/loja?categoria=vasos")  # link antigo
    assert r.status_code == 302 and r.location == "/loja"


@pytest.mark.parametrize("destino", ["", "999", "propria"])
def test_excluir_com_destino_invalido_nao_apaga(painel, destino):
    cid = criar("Vasos", "vasos", name="Vaso Lua", slug="vaso-lua")
    painel.post(f"/admin/categorias/{cid}/excluir", data={"destino": cid if destino == "propria" else destino})
    assert db.session.get(Category, cid) is not None


def test_so_admin_mexe_em_categoria(client):
    cid = criar("Vasos", "vasos")
    assert client.get(f"/admin/categorias/{cid}").status_code == 302
    assert client.post(f"/admin/categorias/{cid}/excluir", data={"destino": 0}).status_code == 302
    assert db.session.get(Category, cid) is not None


def test_excluir_so_por_post(painel):
    assert painel.get(f"/admin/categorias/{criar('Vasos', 'vasos')}/excluir").status_code == 405
