# [back-27-seguranca] Arquivo novo: limite de tentativas (senha, cadastro, pedidos).
# A contagem fica na memória do servidor: sem dependência e sem tabela nova. Se o site rodar em vários processos,
# cada um conta sozinho, e ela recomeça quando o servidor reinicia. Segura robô de adivinhar senha, não um ataque grande.
import time
from threading import Lock

from flask import current_app, request

_trava = Lock()
MUITAS_CHAVES = 10_000  # acima disso, joga fora as contagens antigas


def ip() -> str | None:
    """O endereço de quem visita, ou None se não dá para saber.

    Publicado, o site fica atrás de um intermediário, e sem PROXIES todo mundo pareceria ter o mesmo endereço:
    dez clientes errando a senha bloqueariam a loja inteira. Nesse caso é melhor não contar por endereço."""
    if current_app.config.get("SESSION_COOKIE_SECURE") and not current_app.config["PROXIES"]:
        return None
    return request.remote_addr


def tentar(nome: str, quem: str | None, maximo: int, minutos: float, quantas: int = 1) -> bool:  # [back-30-correcoes-do-scan] + quantas
    """Conta mais uma tentativa (ou mais de uma, com quantas=). Devolve False quando passou do limite."""
    if quem is None:
        return True
    contas, agora = current_app.extensions.setdefault("limites", {}), time.time()
    with _trava:
        if len(contas) > MUITAS_CHAVES:
            for chave in [c for c, vezes in contas.items() if vezes[-1] < agora - 3600]:
                del contas[chave]
        recentes = [t for t in contas.get((nome, quem), []) if t > agora - minutos * 60]
        if len(recentes) + quantas > maximo:
            return False
        contas[(nome, quem)] = recentes + [agora] * quantas
        return True


def acertou(nome: str, quem: str | None, tudo: bool = False) -> None:
    """A tentativa deu certo: tira ela da conta (ou zera a conta, com tudo=True)."""
    contas = current_app.extensions.get("limites", {})
    with _trava:
        restam = [] if tudo else contas.get((nome, quem), [])[:-1]
        if restam:
            contas[(nome, quem)] = restam
        else:
            contas.pop((nome, quem), None)
