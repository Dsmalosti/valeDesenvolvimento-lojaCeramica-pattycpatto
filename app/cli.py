import click

from .extensions import db
from .models import User


def register_cli(app):
    @app.cli.command("create-admin")
    @click.argument("email")
    @click.argument("password")
    @click.option("--name", default="Administrador")
    def create_admin(email, password, name):
        """Cria um usuário administrador: flask create-admin email senha"""
        user = User.query.filter_by(email=email).first() or User(email=email, name=name)
        user.is_admin = True
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Admin {email} pronto.")
