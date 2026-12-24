from urllib.parse import quote  # [back-30-correcoes-do-scan]

from flask import current_app  # [back-19-data-de-entrega]

from .prazos import dia_em_brasilia, em_brasilia, por_extenso, somar_dias_uteis  # [back-19-data-de-entrega]


def brl(cents: int) -> str:
    """1234567 -> 'R$ 12.345,67'"""
    value = f"{cents / 100:,.2f}"
    return "R$ " + value.replace(",", "X").replace(".", ",").replace("X", ".")


# [back-30-correcoes-do-scan] novo: um e-mail como "a?bcc=outro@..." punha outra pessoa em cópia quando a Patricia clicava.
def mailto(email: str) -> str:
    """O endereço do link de e-mail, sem deixar que ele traga outros campos (cópia, assunto, texto)."""
    return "mailto:" + quote(email, safe="@")


# [back-01-base-vitrine] Novo: o painel mostrava o status em inglês ("pending", "paid").
STATUS_PEDIDO = {
    "pending": "Aguardando pagamento",
    "paid": "Pago, a preparar",
    "shipped": "Enviado",
    "delivered": "Entregue",
    "cancelled": "Cancelado",
}


def status_pedido(status) -> str:
    """OrderStatus.PAID ou 'paid' -> 'Pago, a preparar'"""
    valor = getattr(status, "value", status)
    return STATUS_PEDIDO.get(valor, valor)


# [back-17-frete-e-dados-de-entrega] novos: no banco ficam só os números; na tela, com pontos e traço.
def cpf(numeros: str) -> str:
    """'52998224725' -> '529.982.247-25'"""
    return f"{numeros[:3]}.{numeros[3:6]}.{numeros[6:9]}-{numeros[9:]}"


def telefone(numeros: str) -> str:
    """'11987654321' -> '(11) 98765-4321'"""
    return f"({numeros[:2]}) {numeros[2:-4]}-{numeros[-4:]}"


# [back-19-data-de-entrega] novo: 6 -> 'terça, 29/dez'. Soma os dias para postar e o prazo dos Correios, só em dias úteis.
# No pedido já feito, conta a partir do dia da compra. Com 0, devolve o último dia para postar.
def chegada(dias_dos_correios: int, comprado_em=None) -> str:
    total = current_app.config["DIAS_PARA_POSTAR"] + dias_dos_correios
    return por_extenso(somar_dias_uteis(dia_em_brasilia(comprado_em), total))


# [back-26-area-da-cliente] novo: o banco guarda a hora em UTC. Antes o painel mostrava 3 horas a mais que o relógio da Patricia.
def data_hora(quando, formato: str = "%d/%m/%Y às %H:%M") -> str:
    return em_brasilia(quando).strftime(formato) if quando else ""
