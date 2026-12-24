# [back-27-seguranca] Arquivo novo: o que protege todas as páginas do site.
import secrets

from flask import g, render_template
from flask_wtf.csrf import CSRFError
from werkzeug.middleware.proxy_fix import ProxyFix


def nonce() -> str:
    """Senha de uso único dos scripts escritos dentro da página: <script nonce="{{ nonce() }}">."""
    if "nonce" not in g:
        g.nonce = secrets.token_urlsafe(16)
    return g.nonce


def proteger(app) -> None:
    if app.config["PROXIES"]:
        # Só o endereço da visita (x_for). O resto continua vindo do servidor.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=app.config["PROXIES"], x_proto=0)

    app.context_processor(lambda: {"nonce": nonce})

    @app.after_request
    def cabecalhos(resp):
        # CSP: o navegador só roda scripts deste site ou com o nonce da página. Um script plantado por outra pessoa não roda.
        # style 'unsafe-inline': as telas usam style="..." em muitos lugares. blob: é a prévia da foto no painel.
        # Não há form-action: o botão de pagar termina no Mercado Pago, e a regra poderia travar a compra.
        script = f" 'nonce-{g.nonce}'" if "nonce" in g else ""
        resp.headers.setdefault("Content-Security-Policy", "; ".join([
            "default-src 'self'", f"script-src 'self'{script}", "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: blob:", "connect-src 'self' https://viacep.com.br",
            "object-src 'none'", "base-uri 'self'", "frame-ancestors 'none'"]))
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if app.config.get("SESSION_COOKIE_SECURE"):
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return resp

    @app.errorhandler(CSRFError)
    def formulario_vencido(erro):
        app.logger.warning("Formulário recusado: %s", erro.description)
        return render_template("erro.html", titulo="Esta página venceu",
                               texto="Volte, recarregue a página e tente de novo. Nada foi enviado."), 400

    @app.errorhandler(429)
    def devagar(erro):
        return render_template("erro.html", titulo="Muitas tentativas seguidas",
                               texto="Espere alguns minutos e tente de novo. Se precisar, chame a Patricia no WhatsApp."), 429
