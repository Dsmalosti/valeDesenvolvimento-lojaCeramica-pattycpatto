import os
import re
import unicodedata
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

from ..extensions import db
from ..models import Category, Product, ProductImage  # [back-03-fotos-e-medidas] + ProductImage

ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp"}
MAX_FOTOS = 8  # [back-03-fotos-e-medidas] novo: limite de fotos por peça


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

    # [back-03-fotos-e-medidas] antes recebia image_file (uma foto) e trocava product.image.
    # Agora image_files pode ser uma foto ou uma lista: cada uma entra no fim da galeria.
    def save(self, product: Product | None, data: dict, image_files=None) -> Product:
        product = product or Product()
        product.name = data["name"]
        product.slug = slugify(data["name"])
        product.description = data.get("description", "")
        product.price_cents = int(round(float(data["price"]) * 100))
        product.stock = int(data.get("stock", 0))
        product.is_active = bool(data.get("is_active", True))
        product.category_id = data.get("category_id") or None
        # [back-03-fotos-e-medidas] novo: peso e medidas (vazio vira None).
        for campo in ("weight_g", "height_cm", "width_cm", "length_cm"):
            valor = data.get(campo)
            setattr(product, campo, int(valor) if valor not in (None, "") else None)
        if image_files is not None and not isinstance(image_files, (list, tuple)):
            image_files = [image_files]
        novas = [f for f in (image_files or []) if f and f.filename]
        if novas:
            self._adotar_foto_antiga(product)
            if len(product.images) + len(novas) > MAX_FOTOS:
                raise ValueError(f"Cada peça pode ter até {MAX_FOTOS} fotos. Remova alguma antes de enviar mais.")
            for f in novas:
                product.images.append(ProductImage(filename=self._store_image(f)))
            self._reordenar(product)
        db.session.add(product)
        db.session.commit()
        return product

    def delete(self, product: Product) -> None:
        # Desativa em vez de apagar, para não quebrar pedidos antigos.
        product.is_active = False
        db.session.commit()

    # [back-03-fotos-e-medidas] novo: escolher a capa e remover foto da galeria.
    def set_cover(self, product: Product, image: ProductImage) -> None:
        self._adotar_foto_antiga(product)
        product.images.remove(image)
        product.images.insert(0, image)
        self._reordenar(product)
        db.session.commit()

    def remove_image(self, product: Product, image: ProductImage) -> None:
        # O arquivo continua na pasta de uploads: só sai da galeria (desfazer é reenviar).
        product.images.remove(image)
        self._reordenar(product)
        db.session.commit()

    @staticmethod
    def _adotar_foto_antiga(product: Product) -> None:
        """Peça salva antes da galeria só tem product.image: vira a primeira foto da galeria."""
        if not product.images and product.image:
            product.images.append(ProductImage(filename=product.image, position=0))

    @staticmethod
    def _reordenar(product: Product) -> None:
        """Numera as fotos em ordem (0 = capa) e copia a capa para product.image,
        que é o que a vitrine, a sacola e o painel usam."""
        for i, foto in enumerate(product.images):
            foto.position = i
        product.image = product.images[0].filename if product.images else None

    def _store_image(self, file) -> str:
        ext = file.filename.rsplit(".", 1)[-1].lower()
        if ext not in ALLOWED_IMAGES:
            raise ValueError("Formato de imagem não permitido.")
        name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
        return name
