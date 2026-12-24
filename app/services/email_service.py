# [back-25-emails] Arquivo novo: os e-mails da loja, pelo Resend. Os textos ficam em templates/emails/.
# Um e-mail que falha nunca pode derrubar uma venda: aqui nada levanta erro, só devolve False e registra.
import json
import os
import re
import time
import urllib.error
import urllib.request

from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer

from ..extensions import db
from ..models import Order, OrderStatus, User

ENDERECO = "https://api.resend.com/emails"
TEMPO_LIMITE = 5          # segundos. O aviso do Mercado Pago espera a resposta, então não pode demorar
VALIDADE_SENHA = 60 * 60  # o link de trocar a senha vale 1 hora


class EmailService:
    def __init__(self):
        self.config = current_app.config

    @property
    def ativo(self) -> bool:
        """O site consegue mandar e-mail? Na demonstração, não."""
        if self.config["EMAIL_PROVIDER"] == "resend":
            return bool(self.config["RESEND_API_KEY"] and self.config["EMAIL_REMETENTE"])
        return current_app.debug or current_app.testing

    # ---------- Os cinco e-mails ----------
    def conta_criada(self, user: User) -> bool:
        return self._enviar(user.email, "Sua conta foi criada", "conta", f"conta-{user.id or int(time.time())}",
                            nome=self.primeiro_nome(user.name), link=self._link("shop.catalog"))

    def trocar_senha(self, user: User) -> bool:
        # A mesma chave por 10 minutos: quem ficar pedindo sem parar não enche a caixa de outra pessoa.
        return self._enviar(user.email, "Trocar a senha da sua conta", "senha", f"senha-{user.id}-{int(time.time() // 600)}",
                            nome=self.primeiro_nome(user.name), link=self._link("auth.reset_password", token=self.criar_token(user)))

    def pedido_pago(self, order: Order, de_novo: bool = False) -> bool:
        return self._enviar(order.customer_email, f"Pagamento confirmado: pedido {order.id}", "pago", self._chave("pago", order, de_novo),
                            nome=self.primeiro_nome(order.customer_name), order=order, link=self._link("checkout.result", order_id=order.id))

    def pedido_enviado(self, order: Order, de_novo: bool = False) -> bool:
        return self._enviar(order.customer_email, f"Seu pedido {order.id} está a caminho", "enviado",
                            self._chave(f"enviado-{order.tracking_code or 'sem-codigo'}", order, de_novo),
                            nome=self.primeiro_nome(order.customer_name), order=order)

    def nova_venda(self, order: Order) -> bool:
        """Para a Patricia. Vai sem CPF nem endereço: isso ela vê no painel, com senha."""
        if not self.config["LOJA_EMAIL"]:
            return False
        a_mais = [i.product_name for i in order.items if i.product.stock < 0]
        return self._enviar(self.config["LOJA_EMAIL"], f"Nova venda: pedido {order.id}", "venda", self._chave("venda", order),
                            order=order, a_mais=a_mais, link=self._link("admin.order_detail", order_id=order.id))

    def reenviar(self, order: Order) -> bool:
        """Botão do painel: manda de novo o e-mail da situação atual do pedido."""
        if order.status == OrderStatus.PAID:
            return self.pedido_pago(order, de_novo=True)
        if order.status == OrderStatus.SHIPPED:
            return self.pedido_enviado(order, de_novo=True)
        return False

    # ---------- Link de trocar a senha ----------
    # O link é assinado com a SECRET_KEY e leva um pedaço da senha atual embaralhada.
    # Quando a senha muda, o link deixa de valer. Assim ele serve uma vez só, sem coluna nova no banco.
    @staticmethod
    def _assinador() -> URLSafeTimedSerializer:
        return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="trocar-senha")

    def criar_token(self, user: User) -> str:
        return self._assinador().dumps([user.id, user.marca_da_senha])  # [back-27-seguranca] a conta foi para o User; antes: self._marca(user)

    def dono_do_token(self, token: str) -> User | None:
        try:
            numero, marca = self._assinador().loads(token, max_age=VALIDADE_SENHA)
        except (BadSignature, ValueError, TypeError):
            return None
        user = db.session.get(User, numero)
        return user if user and user.marca_da_senha == marca else None

    # ---------- Envio ----------
    @staticmethod
    def primeiro_nome(nome: str) -> str:
        """Só letras. Sem isso, alguém criaria uma conta com propaganda no nome, para o site mandar a terceiros."""
        achado = re.match(r"[^\W\d_]{2,20}(?=\s|$)", (nome or "").strip())
        return achado.group() if achado else ""

    def _link(self, rota: str, **valores) -> str:
        # O começo vem da BASE_URL, nunca do endereço da visita: ele pode ser forjado para roubar o link da senha.
        return self.config["BASE_URL"].rstrip("/") + current_app.url_map.bind("").build(rota, valores)

    @staticmethod
    def _chave(tipo: str, order: Order, de_novo: bool = False) -> str:
        """O Resend manda uma vez só cada chave, por 24 horas. Protege de avisos repetidos."""
        fim = time.time() if de_novo else order.created_at.timestamp()
        return f"{tipo}-{order.id}-{int(fim)}"

    def _enviar(self, para: str, assunto: str, modelo: str, chave: str, **dados) -> bool:
        if not para:  # [back-29-apagar-dados-da-cliente] novo: pedido com os dados apagados não tem para quem mandar
            return False
        if not self.ativo:
            if not self.config.get("DEMO"):
                current_app.logger.error("E-mail: %s não saiu, falta configurar o envio.", modelo)
            return False
        try:
            html = current_app.jinja_env.get_template(f"emails/{modelo}.html").render(
                loja=self.config["LOJA"], assunto=assunto, site=self.config["BASE_URL"].rstrip("/"), **dados)
            mensagem = {"from": f"{self.config['LOJA']['nome']} <{self.config['EMAIL_REMETENTE']}>",
                        "to": [para], "subject": assunto, "html": html}
            if self.config["LOJA_EMAIL"]:
                mensagem["reply_to"] = self.config["LOJA_EMAIL"]  # quem responder fala com a Patricia
            if self.config["EMAIL_PROVIDER"] == "resend":
                self._resend(mensagem, chave)
            else:
                self._guardar(mensagem, modelo)
            return True
        except Exception as erro:  # de propósito: nenhuma falha de e-mail pode quebrar a compra
            # O registro leva só o código: a mensagem do erro pode repetir o e-mail da pessoa.
            current_app.logger.error("E-mail: %s falhou (%s).", modelo, getattr(erro, "code", None) or type(erro).__name__)
            return False

    def _resend(self, mensagem: dict, chave: str) -> None:
        """Documentação: https://resend.com/docs/api-reference/emails/send-email"""
        pedido = urllib.request.Request(ENDERECO, method="POST", data=json.dumps(mensagem).encode(), headers={
            "Authorization": "Bearer " + self.config["RESEND_API_KEY"], "Content-Type": "application/json",
            "User-Agent": "pattycpatto/1.0", "Idempotency-Key": chave})
        try:
            with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE):
                pass
        except urllib.error.HTTPError as erro:
            if erro.code != 409:  # 409 = esta chave já foi usada: o e-mail já saiu
                raise

    def _guardar(self, mensagem: dict, modelo: str) -> None:
        """Sem Resend: os testes olham a lista, e no computador o e-mail vira um arquivo em instance/emails."""
        if current_app.testing:
            current_app.extensions.setdefault("emails", []).append(mensagem)
            return
        pasta = os.path.join(current_app.instance_path, "emails")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, f"{time.strftime('%Y%m%d-%H%M%S')}-{modelo}.html"), "w", encoding="utf-8") as arquivo:
            arquivo.write(mensagem["html"])
