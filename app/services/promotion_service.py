# [back-12-promocoes] Arquivo novo: criar, editar, excluir e listar promoções.
from ..extensions import db
from ..models import Product, Promotion
from ..utils.datas import hoje


class PromotionService:
    def list_all(self) -> list[Promotion]:
        """Para o painel: no ar, depois agendadas, depois encerradas (a mais recente primeiro)."""
        ordem = {"no-ar": 0, "agendada": 1, "encerrada": 2}
        todas = Promotion.query.order_by(Promotion.ends_on.desc(), Promotion.id.desc()).all()
        return sorted(todas, key=lambda p: ordem[p.status])

    def vitrine(self) -> list[dict]:
        """Para a loja: promoções no ar com as peças à venda, a que acaba antes primeiro.
        Peça em duas promoções aparece só na que vale para ela."""
        dia = hoje()
        no_ar = (Promotion.query.filter(Promotion.starts_on <= dia, Promotion.ends_on >= dia)
                 .order_by(Promotion.ends_on, Promotion.id).all())
        grupos = []
        for promo in no_ar:
            pecas = [p for p in promo.products if p.is_active and p.promo is promo]
            if pecas:
                # Esgotadas no fim; entre as outras, as mais novas primeiro.
                pecas.sort(key=lambda p: p.created_at, reverse=True)
                pecas.sort(key=lambda p: p.stock <= 0)
                grupos.append({"promo": promo, "products": pecas})
        return grupos

    def save(self, promo: Promotion | None, data: dict) -> Promotion:
        promo = promo or Promotion()
        promo.name = " ".join(data["name"].split())
        promo.percent = data["percent"]
        promo.starts_on, promo.ends_on = data["starts_on"], data["ends_on"]
        promo.products = Product.query.filter(Product.id.in_(data["product_ids"])).all()
        db.session.add(promo)
        db.session.commit()
        return promo

    def delete(self, promo: Promotion) -> None:
        # Nenhuma peça é apagada: só volta ao preço cheio. Pedidos antigos guardam o preço pago.
        db.session.delete(promo)
        db.session.commit()
