# [back-05-deploy-render] Configuração do site de demonstração.
import pytest

from app import create_app
from app.extensions import db
from config import DemoConfig


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(DemoConfig, "SECRET_KEY", "chave-so-do-teste")
    monkeypatch.setattr(DemoConfig, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    app = create_app("demo")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


def test_demo_recusa_chave_padrao(monkeypatch):
    monkeypatch.setattr(DemoConfig, "SECRET_KEY", "dev-inseguro")
    with pytest.raises(RuntimeError):
        create_app("demo")


def test_demo_avisa_e_fica_fora_do_google(demo):
    r = demo.test_client().get("/")
    assert r.status_code == 200
    assert "Site de demonstração" in r.get_data(as_text=True)
    assert "noindex" in r.headers["X-Robots-Tag"]


def test_demo_sem_debug_e_com_pagamento_simulado(demo):
    assert not demo.debug
    assert demo.config["SESSION_COOKIE_SECURE"]
    assert demo.config["PAYMENT_PROVIDER"] == "fake"


def test_fora_da_demo_nao_tem_faixa(client):
    r = client.get("/")
    assert "Site de demonstração" not in r.get_data(as_text=True)
    assert "X-Robots-Tag" not in r.headers
