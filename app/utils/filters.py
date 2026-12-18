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
