# [back-08-metricas-painel] Arquivo novo: os números da tela "Vendas" do painel.
# Só LÊ o banco (pedidos, itens e peças). Não grava nada e não precisou de tabela nova.
from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from ..extensions import db
from ..models import Category, Order, OrderItem, OrderStatus, Payment, PaymentStatus, Product
from ..utils.datas import FUSO  # [back-12-promocoes] antes era definido aqui; agora as promoções também usam


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]

# Pedido pendente ou cancelado não é venda.
STATUS_VENDA = (OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.DELIVERED)

DIAS_RANKING = 90       # mais vendidas e divisão por categoria
DIAS_PARADA = 60        # sem vender há tanto tempo = parada
DIAS_NAO_PAGO = 30      # depois disso a pessoa já desistiu
HORAS_PARA_PAGAR = 1    # quem acabou de sair da sacola ainda pode estar pagando


class MetricsService:
    def __init__(self, agora: datetime | None = None):
        # "agora" só é passado nos testes. Sem fuso, porque é assim que o banco devolve.
        self.agora = agora or datetime.now(timezone.utc).replace(tzinfo=None)

    def resumo(self) -> dict:
        return {
            "mes": self.mes(), "nao_pagos": self.nao_pagos(), "mais_vendidas": self.mais_vendidas(),
            "paradas": self.paradas(), "categorias": self.categorias(), "voltaram": self.voltaram(),
            "dias_ranking": DIAS_RANKING, "dias_parada": DIAS_PARADA, "dias_nao_pago": DIAS_NAO_PAGO,
        }

    # ---------- O que conta como venda ----------
    def _e_venda(self):
        """Filtro usado em todas as contas: pedido pago que não teve o dinheiro devolvido."""
        devolvido = Order.payments.any(Payment.status == PaymentStatus.REFUNDED)
        return db.and_(Order.status.in_(STATUS_VENDA), ~devolvido)

    def _soma(self, inicio: datetime, fim: datetime) -> tuple[int, int]:
        """(quantos pedidos, total em centavos) vendidos no período."""
        # [back-17-frete-e-dados-de-entrega] antes somava total_cents. O frete paga a etiqueta, não é venda: fica de fora.
        qtd, total = (db.session.query(func.count(Order.id), func.coalesce(func.sum(Order.total_cents - Order.shipping_cents), 0))
                      .filter(self._e_venda(), Order.created_at >= inicio, Order.created_at <= fim).one())
        return int(qtd), int(total)

    # ---------- Números do topo ----------
    def mes(self) -> dict:
        local = self.agora + FUSO
        inicio_local = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        anterior_local = (inicio_local - timedelta(days=1)).replace(day=1)
        # Compara com o MESMO trecho do mês anterior (do dia 1 até o dia e a hora de agora). Comparar
        # com o mês inteiro faria todo começo de mês parecer ruim. O min() cuida do mês mais curto.
        fim_anterior_local = min(anterior_local + (local - inicio_local), inicio_local - timedelta(microseconds=1))

        pedidos, total = self._soma(inicio_local - FUSO, self.agora)
        _, anterior = self._soma(anterior_local - FUSO, fim_anterior_local - FUSO)
        return {
            "nome": MESES[local.month - 1], "dia": fim_anterior_local.day,
            "pedidos": pedidos, "total_cents": total,
            "medio_cents": round(total / pedidos) if pedidos else None,
            "anterior_nome": MESES[anterior_local.month - 1], "anterior_cents": anterior,
        }

    def nao_pagos(self) -> dict:
        """Quem fechou o pedido e não pagou: só o último de cada cliente, e fora quem já comprou depois."""
        pendentes = (Order.query.filter(Order.status == OrderStatus.PENDING,
                                        Order.created_at >= self.agora - timedelta(days=DIAS_NAO_PAGO),
                                        Order.created_at <= self.agora - timedelta(hours=HORAS_PARA_PAGAR))
                     .order_by(Order.created_at.desc(), Order.id.desc()).all())
        email = func.lower(Order.customer_email)
        ultima_compra = dict(db.session.query(email, func.max(Order.created_at))
                             .filter(self._e_venda()).group_by(email).all())
        por_cliente = {}
        for pedido in pendentes:
            chave = pedido.customer_email.lower()
            comprou = ultima_compra.get(chave)
            if chave not in por_cliente and not (comprou and comprou >= pedido.created_at):
                por_cliente[chave] = pedido
        pedidos = list(por_cliente.values())
        return {"pedidos": pedidos, "total_cents": sum(p.total_cents for p in pedidos)}

    # ---------- Listas ----------
    def mais_vendidas(self, limite: int = 5) -> list[dict]:
        qtd = func.sum(OrderItem.quantity)
        total = func.sum(OrderItem.quantity * OrderItem.unit_price_cents)
        linhas = (db.session.query(Product, qtd, total)
                  .join(OrderItem, OrderItem.product_id == Product.id).join(Order, Order.id == OrderItem.order_id)
                  .filter(self._e_venda(), Order.created_at >= self.agora - timedelta(days=DIAS_RANKING))
                  .group_by(Product.id).order_by(qtd.desc(), total.desc(), Product.name).limit(limite).all())
        return [{"peca": p, "qtd": int(q), "total_cents": int(t)} for p, q, t in linhas]

    def paradas(self) -> list[dict]:
        """Peças à venda, com estoque, sem vender há DIAS_PARADA dias. A mais parada vem primeiro."""
        ultima_venda = dict(db.session.query(OrderItem.product_id, func.max(Order.created_at))
                            .join(Order, Order.id == OrderItem.order_id)
                            .filter(self._e_venda()).group_by(OrderItem.product_id).all())
        paradas = []
        for peca in Product.query.filter(Product.is_active.is_(True), Product.stock > 0):
            desde = ultima_venda.get(peca.id) or peca.created_at
            if desde is None:  # peça muito antiga, sem data: não dá para saber
                continue
            dias = (self.agora - desde).days
            if dias >= DIAS_PARADA:
                paradas.append({"peca": peca, "dias": dias, "ja_vendeu": peca.id in ultima_venda})
        return sorted(paradas, key=lambda i: (-i["dias"], i["peca"].name))

    def categorias(self) -> list[dict]:
        total = func.sum(OrderItem.quantity * OrderItem.unit_price_cents)
        linhas = (db.session.query(Category.name, total).select_from(OrderItem)
                  .join(Order, Order.id == OrderItem.order_id).join(Product, Product.id == OrderItem.product_id)
                  .outerjoin(Category, Category.id == Product.category_id)
                  .filter(self._e_venda(), Order.created_at >= self.agora - timedelta(days=DIAS_RANKING))
                  .group_by(Category.name).order_by(total.desc()).all())
        soma = sum(int(t) for _, t in linhas)
        return [{"nome": nome or "Sem categoria", "total_cents": int(t),
                 "parte": round(100 * int(t) / soma) if soma else 0} for nome, t in linhas]

    def voltaram(self, limite: int = 5) -> list[dict]:
        """Clientes com duas compras ou mais, reconhecidos pelo e-mail."""
        # [back-17-frete-e-dados-de-entrega] antes: func.sum(Order.total_cents), com o frete
        email, qtd, total = (func.lower(Order.customer_email), func.count(Order.id),
                             func.sum(Order.total_cents - Order.shipping_cents))
        # [back-29-apagar-dados-da-cliente] + customer_email != "": senão os pedidos com dados apagados pareceriam uma cliente só
        linhas = (db.session.query(func.max(Order.customer_name), email, qtd, total).filter(self._e_venda(), Order.customer_email != "")
                  .group_by(email).having(qtd >= 2).order_by(qtd.desc(), total.desc()).limit(limite).all())
        return [{"nome": n, "email": e, "pedidos": int(q), "total_cents": int(t)} for n, e, q, t in linhas]
