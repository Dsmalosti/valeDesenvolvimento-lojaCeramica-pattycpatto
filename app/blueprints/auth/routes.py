from flask import flash, make_response, redirect, render_template, url_for  # [back-25-emails] + make_response
from flask_login import login_required, login_user, logout_user

from ...extensions import db
from ...models import User
from ...services.email_service import EmailService  # [back-25-emails]
from . import bp
from .forms import ForgotForm, LoginForm, RegisterForm, ResetForm  # [back-25-emails] + ForgotForm, ResetForm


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
            EmailService().conta_criada(user)  # [back-25-emails]
            return redirect(url_for("shop.index"))
    return render_template("auth/register.html", form=form)


# [back-25-emails] novas: "Esqueci minha senha". Antes não existia, e quem esquecia perdia a conta.
@bp.route("/esqueci", methods=["GET", "POST"])
def forgot_password():
    form, emails, enviado = ForgotForm(), EmailService(), False
    if emails.ativo and form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            emails.trocar_senha(user)
        enviado = True  # a mesma resposta com ou sem conta, para ninguém descobrir quem é cliente
    return render_template("auth/forgot.html", form=form, enviado=enviado, ativo=emails.ativo)


@bp.route("/senha/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = EmailService().dono_do_token(token)
    if user is None:
        flash("Este link venceu ou já foi usado. Peça outro.")
        return redirect(url_for("auth.forgot_password"))
    form = ResetForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Senha trocada. Entre com a senha nova.")
        return redirect(url_for("auth.login"))
    resposta = make_response(render_template("auth/reset.html", form=form))
    resposta.headers["Referrer-Policy"] = "no-referrer"  # o endereço desta página é secreto
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@bp.route("/sair")
@login_required
def logout():
    logout_user()
    return redirect(url_for("shop.index"))
