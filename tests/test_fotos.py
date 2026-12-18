# [back-03-fotos-e-medidas] Testes da galeria de fotos e do peso e medidas da peça.
import io

import pytest

from app.extensions import db
from app.models import Product, ProductImage


def foto(nome="peca.webp"):
    # Conteúdo qualquer: o servidor só confere a extensão e guarda o arquivo.
    return (io.BytesIO(b"RIFF0000WEBPVP8 "), nome)


@pytest.fixture
def admin(client):
    client.post("/conta/entrar", data={"email": "admin@teste.com", "password": "senha12345"})
    return client


@pytest.fixture(autouse=True)
def uploads(app, tmp_path):
    # Fotos dos testes vão para uma pasta temporária, nunca para static/uploads.
    app.config["UPLOAD_FOLDER"] = str(tmp_path)
    return tmp_path


def dados(**extra):
    base = {"name": "Vaso Azul", "description": "", "price": "89.00", "stock": 3,
            "category_id": 0, "is_active": "y"}
    base.update(extra)
    return base


def test_envia_varias_fotos_e_a_primeira_vira_capa(app, admin, uploads):
    r = admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp"), foto("b.jpg"), foto("c.png")]),
                   content_type="multipart/form-data")
    assert r.status_code == 302
    p = db.session.get(Product, 1)
    assert len(p.images) == 3
    assert [i.position for i in p.images] == [0, 1, 2]
    assert p.image == p.images[0].filename and p.image.endswith("a.webp")
    assert len(list(uploads.iterdir())) == 3


def test_salvar_sem_foto_nova_mantem_a_galeria(app, admin):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp")]), content_type="multipart/form-data")
    admin.post("/admin/produtos/1", data=dados(name="Vaso Azul Grande"), content_type="multipart/form-data")
    p = db.session.get(Product, 1)
    assert p.name == "Vaso Azul Grande" and len(p.images) == 1


def test_peca_antiga_com_foto_unica_entra_na_galeria(app, admin):
    p = db.session.get(Product, 1)
    p.image = "antiga.webp"
    db.session.commit()
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("nova.webp")]), content_type="multipart/form-data")
    p = db.session.get(Product, 1)
    assert [i.filename for i in p.images][0] == "antiga.webp"
    assert p.image == "antiga.webp" and len(p.images) == 2


def test_trocar_capa_e_remover_foto(app, admin):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp"), foto("b.webp")]),
               content_type="multipart/form-data")
    p = db.session.get(Product, 1)
    segunda = p.images[1]
    assert admin.post(f"/admin/produtos/1/fotos/{segunda.id}/capa").status_code == 302
    db.session.expire_all()
    p = db.session.get(Product, 1)
    assert p.images[0].id == segunda.id and p.image == segunda.filename

    assert admin.post(f"/admin/produtos/1/fotos/{segunda.id}/remover").status_code == 302
    db.session.expire_all()
    p = db.session.get(Product, 1)
    assert len(p.images) == 1 and p.images[0].position == 0
    assert p.image == p.images[0].filename


def test_remover_a_ultima_foto_limpa_a_capa(app, admin):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp")]), content_type="multipart/form-data")
    unica = db.session.get(Product, 1).images[0]
    admin.post(f"/admin/produtos/1/fotos/{unica.id}/remover")
    db.session.expire_all()
    p = db.session.get(Product, 1)
    assert p.images == [] and p.image is None


def test_foto_de_outra_peca_da_404(app, admin):
    outra = Product(name="Prato", slug="prato", price_cents=1000, stock=1)
    outra.images.append(ProductImage(filename="x.webp", position=0))
    db.session.add(outra)
    db.session.commit()
    fid = outra.images[0].id
    assert admin.post(f"/admin/produtos/1/fotos/{fid}/remover").status_code == 404
    assert admin.post(f"/admin/produtos/1/fotos/{fid}/capa").status_code == 404


def test_fotos_exigem_admin(client):
    assert client.post("/admin/produtos/1/fotos/1/remover").status_code in (302, 401, 403)


def test_limite_de_oito_fotos(app, admin):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto(f"{i}.webp") for i in range(8)]),
               content_type="multipart/form-data")
    html = admin.post("/admin/produtos/1", data=dados(fotos=[foto("nona.webp")]),
                      content_type="multipart/form-data").get_data(as_text=True)
    assert "até 8 fotos" in html
    assert len(db.session.get(Product, 1).images) == 8


def test_formato_errado_e_recusado(app, admin):
    html = admin.post("/admin/produtos/1", data=dados(fotos=[foto("virus.exe")]),
                      content_type="multipart/form-data").get_data(as_text=True)
    assert "JPG, PNG ou WebP" in html
    assert db.session.get(Product, 1).images == []


def test_peso_e_medidas(app, admin):
    admin.post("/admin/produtos/1", data=dados(weight_g="80", height_cm="4", width_cm="11", length_cm="16"),
               content_type="multipart/form-data")
    p = db.session.get(Product, 1)
    assert (p.weight_g, p.height_cm, p.width_cm, p.length_cm) == (80, 4, 11, 16)
    admin.post("/admin/produtos/1", data=dados(weight_g=""), content_type="multipart/form-data")
    assert db.session.get(Product, 1).weight_g is None


def test_medida_negativa_e_recusada(app, admin):
    html = admin.post("/admin/produtos/1", data=dados(weight_g="-5"),
                      content_type="multipart/form-data").get_data(as_text=True)
    assert "peso em gramas" in html


def test_pagina_da_peca_mostra_todas_as_fotos(app, admin, client):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp"), foto("b.webp"), foto("c.webp")]),
               content_type="multipart/form-data")
    html = client.get("/produto/vaso-azul").get_data(as_text=True)
    for i in db.session.get(Product, 1).images:
        assert i.filename in html
    assert "foto 3 de 3" in html
    assert "processo-maos" not in html   # com várias fotos, sai a foto do ateliê


def test_ficha_da_peca_mostra_a_galeria(app, admin):
    admin.post("/admin/produtos/1", data=dados(fotos=[foto("a.webp"), foto("b.webp")]),
               content_type="multipart/form-data")
    html = admin.get("/admin/produtos/1").get_data(as_text=True)
    assert "Usar como capa" in html and "Segure para remover" in html and ">Capa<" in html
