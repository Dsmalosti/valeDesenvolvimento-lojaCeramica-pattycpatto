def brl(cents: int) -> str:
    """1234567 -> 'R$ 12.345,67'"""
    value = f"{cents / 100:,.2f}"
    return "R$ " + value.replace(",", "X").replace(".", ",").replace("X", ".")
