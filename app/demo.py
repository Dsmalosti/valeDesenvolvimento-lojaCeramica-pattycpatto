# [back-20-banco-da-demo] Arquivo novo: prepara o banco do site de demonstração quando ele liga.
import os
import secrets

from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from flask import current_app
from flask_migrate import upgrade
from sqlalchemy import text

from .cli import PECAS_DEMO, _foto_demo, seed_demo_data
from .extensions import db
from .models import Product, User

TRAVA = 20261219  # número qualquer, igual em todos os servidores


def preparar() -> None:
    """Sem Postgres, o banco nasce do zero a cada vez, como sempre foi. Com Postgres, ele é mantido:
    só cria o que falta e nunca apaga o que foi cadastrado ou comprado."""
    email = (os.getenv("DEMO_ADMIN_EMAIL") or "painel@example.com").lower()
    senha = os.getenv("DEMO_ADMIN_PASSWORD")

    if db.engine.dialect.name != "postgresql":
        db.create_all()
        # Sem senha definida na Vercel, o painel fica trancado com uma senha sorteada que ninguém sabe.
        seed_demo_data(email, senha or secrets.token_urlsafe(32))
        return

    # A Vercel pode ligar vários servidores juntos. A trava faz um preparar o banco e os outros esperarem.
    with db.engine.begin() as conexao:
        conexao.execute(text("SELECT pg_advisory_xact_lock(:n)"), {"n": TRAVA})
        _atualizar_tabelas()
        if db.session.query(Product.id).first() is None:
            seed_demo_data(email, senha or secrets.token_urlsafe(32))
            # Números novos bem longe dos antigos: um navegador que guardou "meu pedido é o 7" do banco
            # temporário não pode ver o pedido 7 de outra pessoa.
            for tabela in ("users", "orders"):
                db.session.execute(text(f"SELECT setval(pg_get_serial_sequence('{tabela}', 'id'), 1000)"))
            db.session.commit()
        else:
            _atualizar_senha(email, senha)
            for peca in PECAS_DEMO:  # as fotos ficam na pasta temporária, que nasce vazia em cada servidor
                _foto_demo(peca[4])
        db.session.remove()


def _atualizar_tabelas() -> None:
    """Roda as migrations, mas só quando há alguma nova."""
    pasta = os.path.join(os.path.dirname(current_app.root_path), "migrations")
    with db.engine.connect() as conexao:
        atual = MigrationContext.configure(conexao).get_current_revision()
    if atual != ScriptDirectory(pasta).get_current_head():
        upgrade(directory=pasta)


def _atualizar_senha(email: str, senha: str | None) -> None:
    """Se a senha do painel mudou na Vercel, muda aqui também."""
    dona = User.query.filter_by(email=email).first()
    if senha and dona and not dona.check_password(senha):
        dona.set_password(senha)
        db.session.commit()
