from flask import abort, flash, redirect, render_template, request, url_for  # [back-23-etiqueta-no-painel] + request  [back-29-apagar-dados-da-cliente] + abort

from ...extensions import db
from ...models import Category, Order, OrderStatus, Product, ProductImage, Promotion  # [back-03-fotos-e-medidas] + ProductImage  [back-12-promocoes] + Promotion
from ...services.category_service import CategoryService  # [back-10-categorias]
from ...services.customer_service import CustomerError, CustomerService  # [back-29-apagar-dados-da-cliente]
from ...services.email_service import EmailService  # [back-25-emails]
from ...services.label_service import LabelError, LabelService  # [back-23-etiqueta-no-painel]
from ...services.payment_service import PaymentService  # [back-24-pagamento-real]
from ...services.payments import PaymentError  # [back-24-pagamento-real]
from ...services.metrics_service import MetricsService  # [back-08-metricas-painel]
from ...services.order_service import OrderService
from ...services.product_service import ProductService  # [back-10-categorias] slugify saiu: agora é usado no CategoryService
from ...services.promotion_service import PromotionService  # [back-12-promocoes]
from ...utils.decorators import admin_required
from ...utils.datas import hoje  # [back-12-promocoes]
from ...utils.filters import status_pedido  # [back-01-base-vitrine]
from . import bp
from .forms import CategoryDeleteForm, CategoryForm, OrderStatusForm, ProductForm, PromotionForm  # [back-10-categorias] + CategoryDeleteForm  [back-12-promocoes] + PromotionForm


# [back-27-seguranca] novo: o painel tem CPF e endereço. Depois de sair, o "voltar" do navegador não mostra uma cópia.
@bp.after_request
def sem_copia(resposta):
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@bp.route("/")
@admin_required
def dashboard():
    stats = {
        "products": Product.query.filter_by(is_active=True).count(),
        "pending": Order.query.filter_by(status=OrderStatus.PENDING).count(),
        "paid": Order.query.filter_by(status=OrderStatus.PAID).count(),
    }
    recent = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    # [back-01-base-vitrine] novo: peças ativas acabando (estoque 0 a 2), para o painel inicial.
    low_stock = (Product.query.filter_by(is_active=True).filter(Product.stock <= 2)
                 .order_by(Product.stock, Product.name).all())
    return render_template("admin/dashboard.html", stats=stats, recent=recent, low_stock=low_stock,
                           atencao=PaymentService().pedidos_com_aviso())  # [back-24-pagamento-real] + atencao


# [back-08-metricas-painel] nova rota: tela "Vendas", só leitura (as contas ficam no MetricsService).
@bp.route("/vendas")
@admin_required
def metrics():
    return render_template("admin/metrics.html", m=MetricsService().resumo())


# ---------- Produtos ----------
@bp.route("/produtos")
@admin_required
def products():
    return render_template("admin/products/list.html",
                           products=Product.query.order_by(Product.name).all())


@bp.route("/produtos/novo", methods=["GET", "POST"])
@bp.route("/produtos/<int:product_id>", methods=["GET", "POST"])
@admin_required
def product_form(product_id=None):
    product = db.get_or_404(Product, product_id) if product_id else None
    form = ProductForm(obj=product)
    form.category_id.choices = [(0, "—")] + [(c.id, c.name) for c in Category.query.order_by(Category.name)]
    if product and not form.is_submitted():
        form.price.data = product.price
    if form.validate_on_submit():
        try:
            ProductService().save(product, form.data, form.fotos.data)  # [back-03-fotos-e-medidas] antes: form.image.data
            flash("Produto salvo.")
            return redirect(url_for("admin.products"))
        except ValueError as exc:
            flash(str(exc))
    return render_template("admin/products/form.html", form=form, product=product)


# [back-03-fotos-e-medidas] novas rotas: escolher a capa e tirar uma foto da galeria.
# A foto é buscada junto com a peça: id de foto de outra peça dá 404.
def _foto_da_peca(product_id: int, foto_id: int):
    product = db.get_or_404(Product, product_id)
    foto = ProductImage.query.filter_by(id=foto_id, product_id=product.id).first_or_404()
    return product, foto


@bp.route("/produtos/<int:product_id>/fotos/<int:foto_id>/capa", methods=["POST"])
@admin_required
def product_image_cover(product_id, foto_id):
    product, foto = _foto_da_peca(product_id, foto_id)
    ProductService().set_cover(product, foto)
    flash("Capa trocada.")
    return redirect(url_for("admin.product_form", product_id=product.id) + "#galeria")


@bp.route("/produtos/<int:product_id>/fotos/<int:foto_id>/remover", methods=["POST"])
@admin_required
def product_image_delete(product_id, foto_id):
    product, foto = _foto_da_peca(product_id, foto_id)
    ProductService().remove_image(product, foto)
    flash("Foto removida.")
    return redirect(url_for("admin.product_form", product_id=product.id) + "#galeria")


@bp.route("/produtos/<int:product_id>/desativar", methods=["POST"])
@admin_required
def product_delete(product_id):
    ProductService().delete(db.get_or_404(Product, product_id))
    flash("Produto desativado.")
    return redirect(url_for("admin.products"))


# ---------- Categorias ----------
@bp.route("/categorias", methods=["GET", "POST"])
@admin_required
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        # [back-10-categorias] antes gravava direto aqui; nome repetido dava erro 500.
        try:
            nova = CategoryService().create(form.name.data)
            flash(f"Categoria {nova.name} criada. Ela já aparece na loja.")
            return redirect(url_for("admin.categories"))
        except ValueError as exc:
            form.name.errors = [str(exc)]
    # [back-10-categorias] antes em ordem alfabética; agora na mesma ordem da loja.
    return render_template("admin/categories.html", form=form, categories=CategoryService().list_all())


# [back-10-categorias] novas rotas: editar o nome e excluir.
def _form_excluir(category):
    form = CategoryDeleteForm()
    # "Nenhuma" vem primeiro: é a opção marcada, para peça não ir parar na categoria errada sem querer.
    form.destino.choices = [(0, "Nenhuma categoria (ficam só em Todas)")]
    form.destino.choices += [(c.id, c.name) for c in CategoryService().list_all() if c.id != category.id]
    return form


@bp.route("/categorias/<int:category_id>", methods=["GET", "POST"])
@admin_required
def category_form(category_id):
    category = db.get_or_404(Category, category_id)
    form = CategoryForm(obj=category)
    if form.validate_on_submit():
        try:
            CategoryService().rename(category, form.name.data)
            flash("Nome da categoria salvo.")
            return redirect(url_for("admin.categories"))
        except ValueError as exc:
            form.name.errors = [str(exc)]
    return render_template("admin/category_form.html", form=form, category=category,
                           delete_form=_form_excluir(category), total=len(category.products))


@bp.route("/categorias/<int:category_id>/excluir", methods=["POST"])
@admin_required
def category_delete(category_id):
    category = db.get_or_404(Category, category_id)
    form = _form_excluir(category)
    if not form.validate_on_submit():
        flash("Escolha para onde vão as peças antes de excluir.")
        return redirect(url_for("admin.category_form", category_id=category.id))
    nome = category.name
    destino = db.session.get(Category, form.destino.data) if form.destino.data else None
    movidas = CategoryService().delete(category, destino)
    onde = f"foram para {destino.name}" if destino else "ficaram sem categoria"
    flash(f"Categoria {nome} excluída." + (f" As peças dela {onde}." if movidas else ""))
    return redirect(url_for("admin.categories"))


# ---------- Promoções ----------
# [back-12-promocoes] novas rotas: listar, criar, editar e excluir.
@bp.route("/promocoes")
@admin_required
def promotions():
    return render_template("admin/promotions.html", promotions=PromotionService().list_all())


@bp.route("/promocoes/nova", methods=["GET", "POST"])
@bp.route("/promocoes/<int:promotion_id>", methods=["GET", "POST"])
@admin_required
def promotion_form(promotion_id=None):
    promo = db.get_or_404(Promotion, promotion_id) if promotion_id else None
    ja_marcadas = [p.id for p in promo.products] if promo else []
    # Peças à venda, mais as desativadas que já estavam na promoção (senão sairiam dela sem aviso).
    pecas = (Product.query.filter(db.or_(Product.is_active.is_(True), Product.id.in_(ja_marcadas)))
             .order_by(Product.name).all())
    form = PromotionForm(obj=promo)
    form.product_ids.choices = [(p.id, p.name) for p in pecas]
    if not form.is_submitted():
        form.product_ids.data = ja_marcadas
        if promo is None:
            form.starts_on.data = hoje()
    if form.validate_on_submit():
        salva = PromotionService().save(promo, form.data)
        flash({"no-ar": f"{salva.name} está no ar. Os preços da loja já mudaram.",
               "agendada": f"{salva.name} está agendada. Começa sozinha em {salva.starts_on:%d/%m/%Y}.",
               "encerrada": f"{salva.name} foi salva, mas o último dia já passou: ela não aparece na loja."}[salva.status])
        return redirect(url_for("admin.promotions"))
    return render_template("admin/promotion_form.html", form=form, promo=promo, products=pecas,
                           categories=CategoryService().list_all())


@bp.route("/promocoes/<int:promotion_id>/excluir", methods=["POST"])
@admin_required
def promotion_delete(promotion_id):
    promo = db.get_or_404(Promotion, promotion_id)
    nome = promo.name
    PromotionService().delete(promo)
    flash(f"Promoção {nome} excluída. As peças voltaram ao preço normal.")
    return redirect(url_for("admin.promotions"))


# ---------- Pedidos ----------
@bp.route("/pedidos")
@admin_required
def orders():
    return render_template("admin/orders.html",
                           orders=Order.query.order_by(Order.created_at.desc()).all())


@bp.route("/pedidos/<int:order_id>", methods=["GET", "POST"])
@admin_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id)
    form = OrderStatusForm(status=order.status.value)
    # [back-01-base-vitrine] antes o rótulo era o valor em inglês (s.value).
    form.status.choices = [(s.value, status_pedido(s)) for s in OrderStatus]
    if form.validate_on_submit():
        avisou = OrderService().update_status(order, OrderStatus(form.status.data))
        flash("Situação salva. A cliente foi avisada por e-mail." if avisou else "Situação salva.")  # [back-25-emails] antes: "Status atualizado."
        return redirect(url_for("admin.order_detail", order_id=order.id))
    return render_template("admin/order_detail.html", order=order, form=form, etiquetas=LabelService(),  # [back-23-etiqueta-no-painel] + etiquetas
                           avisos=PaymentService.avisos(order),  # [back-24-pagamento-real] + avisos
                           emails=EmailService())  # [back-25-emails] + emails


# ---------- Clientes ----------
# [back-29-apagar-dados-da-cliente] novas rotas: a lista de clientes, e a página de uma delas com o "apagar os dados".
# O endereço da página leva o número da conta ou de um pedido, nunca o e-mail: endereço fica no histórico e nos registros.
@bp.route("/clientes")
@admin_required
def customers():
    return render_template("admin/customers.html", clientes=CustomerService().listar())


@bp.route("/clientes/conta/<int:user_id>", methods=["GET", "POST"])
@bp.route("/clientes/pedido/<int:order_id>", methods=["GET", "POST"])
@admin_required
def customer(user_id=None, order_id=None):
    servico = CustomerService()
    if request.method == "POST":
        if not request.form.get("confirmo"):
            flash("Marque que foi a própria cliente quem pediu. Nada foi apagado.")
            return redirect(request.path)
        try:
            servico.apagar(user_id, order_id)
            flash("Dados apagados. Agora avise a pessoa que já foi feito.")
            return redirect(url_for("admin.customers"))
        except CustomerError as erro:
            flash(str(erro))
    cliente = servico.buscar(user_id, order_id)
    if cliente is None:
        if request.method == "POST":
            return redirect(url_for("admin.customers"))
        abort(404)
    return render_template("admin/customer.html", cliente=cliente, impedimentos=servico.impedimentos(cliente),
                           na_garantia=servico.na_garantia(cliente))


# [back-25-emails] nova: manda de novo o e-mail da situação atual (a cliente não achou, ou o envio falhou)
@bp.route("/pedidos/<int:order_id>/email", methods=["POST"])
@admin_required
def email_resend(order_id):
    order = db.get_or_404(Order, order_id)
    flash("E-mail enviado para a cliente." if EmailService().reenviar(order)
          else "O e-mail não saiu. Tente de novo em instantes ou chame a cliente no WhatsApp.")
    return redirect(url_for("admin.order_detail", order_id=order_id))


# [back-24-pagamento-real] nova: pergunta ao Mercado Pago como está o pagamento deste pedido
@bp.route("/pedidos/<int:order_id>/pagamento/conferir", methods=["POST"])
@admin_required
def payment_check(order_id):
    order = db.get_or_404(Order, order_id)
    try:
        PaymentService().conferir(order)
        flash("Pagamento conferido no Mercado Pago.")
    except PaymentError:
        flash("O Mercado Pago não respondeu. Tente de novo em instantes.")
    return redirect(url_for("admin.order_detail", order_id=order_id))


# [back-23-etiqueta-no-painel] novas rotas: gerar, atualizar e imprimir a etiqueta, e colar um código de rastreio.
def _volta_ao_pedido(order_id):
    return redirect(url_for("admin.order_detail", order_id=order_id) + "#etiqueta")


@bp.route("/pedidos/<int:order_id>/etiqueta", methods=["POST"])
@admin_required
def label_create(order_id):
    db.get_or_404(Order, order_id)
    try:
        LabelService().criar(order_id)
        flash("Etiqueta criada. Agora é só pagar na SuperFrete.")
    except LabelError as erro:
        flash(str(erro))
    return _volta_ao_pedido(order_id)


@bp.route("/pedidos/<int:order_id>/etiqueta/atualizar", methods=["POST"])
@admin_required
def label_refresh(order_id):
    order = db.get_or_404(Order, order_id)
    try:
        LabelService().atualizar(order)
        flash({"pending": "A SuperFrete ainda não confirmou o pagamento da etiqueta.",
               "released": "Etiqueta paga. Pode imprimir.", "posted": "Pacote postado.",
               "delivered": "Pacote entregue.", "cancelled": "Esta etiqueta foi cancelada na SuperFrete."}[order.label_status])
    except LabelError as erro:
        flash(str(erro))
    return _volta_ao_pedido(order_id)


@bp.route("/pedidos/<int:order_id>/etiqueta/imprimir", methods=["POST"])
@admin_required
def label_print(order_id):
    order = db.get_or_404(Order, order_id)
    servico = LabelService()
    if servico.is_demo and order.tracking_code:
        return render_template("admin/etiqueta_demo.html", order=order)
    try:
        return redirect(servico.link_impressao(order))
    except LabelError as erro:
        flash(str(erro))
        return _volta_ao_pedido(order_id)


@bp.route("/pedidos/<int:order_id>/rastreio", methods=["POST"])
@admin_required
def tracking_save(order_id):
    order = db.get_or_404(Order, order_id)
    try:
        avisou = LabelService().salvar_rastreio(order, request.form.get("codigo", ""))
        flash(("Código de rastreio salvo." + (" A cliente foi avisada por e-mail." if avisou else ""))  # [back-25-emails] + aviso
              if order.tracking_code else "Código de rastreio apagado.")
    except LabelError as erro:
        flash(str(erro))
    return _volta_ao_pedido(order_id)
