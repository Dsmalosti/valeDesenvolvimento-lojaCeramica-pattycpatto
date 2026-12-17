from flask import flash, redirect, render_template, url_for
from flask_login import login_required, login_user, logout_user

from ...extensions import db
from ...models import User
from . import bp
from .forms import LoginForm, RegisterForm


@bp.route("/entrar", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for("admin.dashboard" if user.is_admin else "shop.index"))
        flash("E-mail ou senha inválidos.")
    return render_template("auth/login.html", form=form)


@bp.route("/cadastro", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("E-mail já cadastrado.")
        else:
            user = User(name=form.name.data, email=form.email.data.lower())
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            return redirect(url_for("shop.index"))
    return render_template("auth/register.html", form=form)


@bp.route("/sair")
@login_required
def logout():
    logout_user()
    return redirect(url_for("shop.index"))
