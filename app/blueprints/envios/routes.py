# [back-23-etiqueta-no-painel] Arquivo novo: a SuperFrete avisa aqui quando a etiqueta é paga, postada ou entregue.
from flask import abort, request

from ...services.label_service import LabelError, LabelService
from . import bp


@bp.route("/webhook", methods=["POST"])
def webhook():
    try:
        if not LabelService().receber_aviso(request.get_data(), request.headers.get("X-ME-Signature", "")):
            abort(400)
    except LabelError:
        abort(503)  # a SuperFrete tenta de novo em 15 minutos
    return "", 200
