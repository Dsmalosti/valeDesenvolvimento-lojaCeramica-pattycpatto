from flask import session

from ..models import Product

SESSION_KEY = "cart"
MAXIMO = 5  # [back-27-seguranca] quantidade máxima de cada peça na sacola  [back-30-correcoes-do-scan] antes: 99
MAXIMO_PECAS = 30  # [back-30-correcoes-do-scan] novo: quantas peças diferentes cabem na sacola


class CartService:
    """Carrinho guardado na sessão: {product_id(str): quantidade}."""

    def _cart(self) -> dict:
        return session.setdefault(SESSION_KEY, {})

    # [back-30-correcoes-do-scan] antes: qualquer número entrava, mesmo sem existir a peça, e cada um virava uma consulta ao banco.
    # Agora devolve False se a peça não está à venda, e um aviso se passou de algum limite.
    def add(self, product_id: int, quantity: int = 1) -> bool | str:
        if Product.query.filter_by(id=product_id, is_active=True).first() is None:
            return False
        cart = self._cart()
        key = str(product_id)
        if key not in cart and len(cart) >= MAXIMO_PECAS:
            return f"Cabem até {MAXIMO_PECAS} peças diferentes em cada pedido. Para mais, chame a Patricia no WhatsApp."
        # [back-27-seguranca] antes: aceitava número negativo, e uma peça com -2 unidades virava desconto no total do pedido.
        pedida = cart.get(key, 0) + max(quantity, 1)
        cart[key] = min(pedida, MAXIMO)
        session.modified = True
        if pedida > MAXIMO:  # [back-30-correcoes-do-scan] novo: antes cortava sem avisar
            return f"Cada pedido leva até {MAXIMO} unidades de cada peça. Para mais, chame a Patricia no WhatsApp."
        return True

    def update(self, product_id: int, quantity: int) -> None:
        cart = self._cart()
        if quantity <= 0:
            cart.pop(str(product_id), None)
        elif str(product_id) in cart:  # [back-30-correcoes-do-scan] antes: else, e dava para pôr peça nova por aqui
            cart[str(product_id)] = min(quantity, MAXIMO)  # [back-27-seguranca] antes: sem máximo
        session.modified = True

    def clear(self) -> None:
        session.pop(SESSION_KEY, None)

    def count(self) -> int:
        return sum(session.get(SESSION_KEY, {}).values())

    def items(self) -> list[dict]:
        # [back-30-correcoes-do-scan] antes: uma consulta ao banco por peça. Agora uma só, para a sacola toda.
        guardado = {int(pid): min(qty, MAXIMO) for pid, qty in list(session.get(SESSION_KEY, {}).items())[:MAXIMO_PECAS]}
        pecas = {p.id: p for p in Product.query.filter(Product.id.in_(guardado))} if guardado else {}
        result = []
        for pid, qty in guardado.items():
            product = pecas.get(pid)
            if product and product.is_active and qty > 0:  # [back-27-seguranca] + qty > 0, para sacolas antigas
                result.append({"product": product, "quantity": qty,
                               "subtotal_cents": product.final_cents * qty})  # [back-12-promocoes] antes: price_cents (preço cheio)
        return result

    def total_cents(self) -> int:
        return sum(i["subtotal_cents"] for i in self.items())
