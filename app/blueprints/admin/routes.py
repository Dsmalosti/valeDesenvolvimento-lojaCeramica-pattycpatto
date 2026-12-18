from flask import flash, redirect, render_template, url_for

from ...extensions import db
from ...models import Category, Order, OrderStatus, Product
from ...services.order_service import OrderService
from ...services.product_service import ProductService, slugify
from ...utils.decorators import admin_required
from ...utils.filters import status_pedido  # [back-01-base-vitrine]
from . import bp
from .forms import CategoryForm, OrderStatusForm, ProductForm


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
    return render_template("admin/dashboard.html", stats=stats, recent=recent, low_stock=low_stock)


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
            ProductService().save(product, form.data, form.image.data)
            flash("Produto salvo.")
            return redirect(url_for("admin.products"))
        except ValueError as exc:
            flash(str(exc))
    return render_template("admin/products/form.html", form=form, product=product)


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
        db.session.add(Category(name=form.name.data, slug=slugify(form.name.data)))
        db.session.commit()
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html", form=form,
                           categories=Category.query.order_by(Category.name).all())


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
        OrderService().update_status(order, OrderStatus(form.status.data))
        flash("Status atualizado.")
        return redirect(url_for("admin.order_detail", order_id=order.id))
    return render_template("admin/order_detail.html", order=order, form=form)
