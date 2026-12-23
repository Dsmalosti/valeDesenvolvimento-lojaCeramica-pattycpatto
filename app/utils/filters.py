def brl(cents: int) -> str:
    """1234567 -> 'R$ 12.345,67'"""
    value = f"{cents / 100:,.2f}"
    return "R$ " + value.replace(",", "X").replace(".", ",").replace("X", ".")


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
