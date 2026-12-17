import os
import re
import unicodedata
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

from ..extensions import db
from ..models import Category, Product

ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp"}


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class ProductService:
    def list_active(self, category_slug: str | None = None):
        query = Product.query.filter_by(is_active=True)
        if category_slug:
            query = query.join(Category).filter(Category.slug == category_slug)
        return query.order_by(Product.created_at.desc()).all()

    def get_by_slug(self, slug: str) -> Product:
        return Product.query.filter_by(slug=slug, is_active=True).first_or_404()

    def save(self, product: Product | None, data: dict, image_file=None) -> Product:
        product = product or Product()
        product.name = data["name"]
        product.slug = slugify(data["name"])
        product.description = data.get("description", "")
        product.price_cents = int(round(float(data["price"]) * 100))
        product.stock = int(data.get("stock", 0))
        product.is_active = bool(data.get("is_active", True))
        product.category_id = data.get("category_id") or None
        if image_file and image_file.filename:
            product.image = self._store_image(image_file)
        db.session.add(product)
        db.session.commit()
        return product

    def delete(self, product: Product) -> None:
        # Desativa em vez de apagar, para não quebrar pedidos antigos.
        product.is_active = False
        db.session.commit()

    def _store_image(self, file) -> str:
        ext = file.filename.rsplit(".", 1)[-1].lower()
        if ext not in ALLOWED_IMAGES:
            raise ValueError("Formato de imagem não permitido.")
        name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
        return name
