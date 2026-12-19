from flask import session

from ..extensions import db
from ..models import Product

SESSION_KEY = "cart"


class CartService:
    """Carrinho guardado na sessão: {product_id(str): quantidade}."""

    def _cart(self) -> dict:
        return session.setdefault(SESSION_KEY, {})

    def add(self, product_id: int, quantity: int = 1) -> None:
        cart = self._cart()
        key = str(product_id)
        cart[key] = cart.get(key, 0) + quantity
        session.modified = True

    def update(self, product_id: int, quantity: int) -> None:
        cart = self._cart()
        if quantity <= 0:
            cart.pop(str(product_id), None)
        else:
            cart[str(product_id)] = quantity
        session.modified = True

    def clear(self) -> None:
        session.pop(SESSION_KEY, None)

    def count(self) -> int:
        return sum(session.get(SESSION_KEY, {}).values())

    def items(self) -> list[dict]:
        result = []
        for pid, qty in session.get(SESSION_KEY, {}).items():
            product = db.session.get(Product, int(pid))
            if product and product.is_active:
                result.append({"product": product, "quantity": qty,
                               "subtotal_cents": product.final_cents * qty})  # [back-12-promocoes] antes: price_cents (preço cheio)
        return result

    def total_cents(self) -> int:
        return sum(i["subtotal_cents"] for i in self.items())
