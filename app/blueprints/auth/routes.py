import re  # [back-26-area-da-cliente]

from flask import flash, make_response, redirect, render_template, request, session, url_for  # [back-25-emails] + make_response  [back-26-area-da-cliente] + request, session
from flask_login import current_user, login_required, login_user, logout_user  # [back-26-area-da-cliente] + current_user
from sqlalchemy import func  # [back-26-area-da-cliente]

from ...extensions import db
from ...models import Order, User  # [back-26-area-da-cliente] + Order
from ...services.email_service import EmailService  # [back-25-emails]
from . import bp
from .forms import ForgotForm, LoginForm, RegisterForm, ResetForm  # [back-25-emails] + ForgotForm, ResetForm


# [back-26-area-da-cliente] nova: a área da cliente. Só os pedidos feitos com a conta dela.
@bp.route("/")
@login_required
def account():
    if current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    pedidos = Order.query.filter_by(user_id=current_user.id).order_by(Order.id.desc()).all()
    return render_template("auth/account.html", pedidos=pedidos)


@bp.after_request
def sem_copia(resposta):
    # Depois de sair, o botão "voltar" do navegador não pode mostrar os pedidos da outra pessoa.
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


def _destino() -> str | None:
    """A página que pediu o login (?next=). Só aceita caminho deste site, para um link falso não levar a outro endereço."""
    alvo = request.args.get("next", "")
    return alvo if re.fullmatch(r"/(?![/\\])[\w\-/.?=&%]*", alvo, re.ASCII) else None


def _guardar_pedidos(user: User) -> int:
    """Compra feita sem entrar: passa para a conta. Só se foi neste navegador E com o mesmo e-mail,
    porque o e-mail sozinho não prova nada: qualquer um pode criar conta com o de outra pessoa."""
    feitos = Order.query.filter(Order.id.in_(session.get("pedidos", [])), Order.user_id.is_(None),
                                func.lower(Order.customer_email) == user.email).all()
    for order in feitos:
        order.user = user
    db.session.commit()
    return len(feitos)


@bp.route("/entrar", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.account"))  # [back-26-area-da-cliente] antes mostrava o formulário a quem já entrou
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            _guardar_pedidos(user)  # [back-26-area-da-cliente]
            # [back-26-area-da-cliente] antes: painel ou Home, sempre. Agora volta para a página que pediu o login, ou vai para os pedidos.
            return redirect(_destino() or url_for("admin.dashboard" if user.is_admin else "auth.account"))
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
            # [back-26-area-da-cliente] antes: sempre a Home. Quem acabou de comprar vai direto para o pedido.
            return redirect(url_for("auth.account" if _guardar_pedidos(user) else "shop.index"))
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
    session.pop("pedidos", None)  # [back-26-area-da-cliente] num aparelho dividido, os pedidos não ficam abertos para a próxima pessoa
    return redirect(url_for("shop.index"))
