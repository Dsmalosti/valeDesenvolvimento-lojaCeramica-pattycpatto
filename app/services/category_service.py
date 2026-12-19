# [back-10-categorias] Arquivo novo: criar, renomear e excluir categorias.
# Antes a rota do painel só criava, e um nome repetido derrubava a página (erro 500).
from sqlalchemy import func

from ..extensions import db
from ..models import Category, Product
from .product_service import slugify


class CategoryService:
    def list_all(self) -> list[Category]:
        """Na ordem em que foram criadas: Biojoias primeiro, as novas no fim."""
        return Category.query.order_by(Category.id).all()

    def create(self, name: str) -> Category:
        name = self._nome_valido(name)
        category = Category(name=name, slug=self._slug_livre(name))
        db.session.add(category)
        db.session.commit()
        return category

    def rename(self, category: Category, name: str) -> None:
        # O endereço (slug) não muda de propósito: links já mandados no Instagram e no WhatsApp continuam valendo.
        category.name = self._nome_valido(name, category.id)
        db.session.commit()

    def delete(self, category: Category, destino: Category | None = None) -> int:
        """Exclui a categoria e devolve quantas peças mudaram de lugar. Nenhuma peça é apagada:
        elas vão para a categoria de destino ou, sem destino, ficam só em "Todas"."""
        if destino is not None and destino.id == category.id:
            raise ValueError("Escolha outra categoria para as peças.")
        movidas = (Product.query.filter_by(category_id=category.id)
                   .update({"category_id": destino.id if destino else None}))
        db.session.expire(category)  # a lista de peças em memória ficou velha
        db.session.delete(category)
        db.session.commit()
        return movidas

    @staticmethod
    def _nome_valido(name: str, id_atual: int | None = None) -> str:
        name = " ".join((name or "").split())
        if not slugify(name):
            raise ValueError("Use letras ou números no nome da categoria.")
        # Compara em Python porque o lower() do SQLite não entende acento ("ÁGUA" e "água").
        if any(c.name.lower() == name.lower() and c.id != id_atual for c in Category.query):
            raise ValueError(f"Já existe uma categoria chamada {name}.")
        return name

    @staticmethod
    def _slug_livre(name: str) -> str:
        base = slugify(name)[:70]
        slug, n = base, 2
        while db.session.query(func.count(Category.id)).filter_by(slug=slug).scalar():
            slug, n = f"{base}-{n}", n + 1
        return slug
