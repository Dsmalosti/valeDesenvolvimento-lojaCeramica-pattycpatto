from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, DecimalField, IntegerField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, NumberRange, Optional


class ProductForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired("Dê um nome à peça.")])  # [back-01-base-vitrine] mensagem em português (antes: padrão em inglês)
    description = TextAreaField("Descrição")
    price = DecimalField("Preço (R$)", places=2, validators=[DataRequired("Informe o preço."), NumberRange(min=0, message="O preço não pode ser negativo.")])  # [back-01-base-vitrine] mensagens em português
    stock = IntegerField("Estoque", default=0, validators=[NumberRange(min=0, message="O estoque não pode ser negativo.")])  # [back-01-base-vitrine] mensagem em português
    category_id = SelectField("Categoria", coerce=int, validators=[Optional()])
    image = FileField("Imagem", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Envie uma foto em JPG, PNG ou WebP.")])
    is_active = BooleanField("Ativo", default=True)


class CategoryForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired("Dê um nome à categoria.")])  # [back-01-base-vitrine] mensagem em português (antes: padrão em inglês)


class OrderStatusForm(FlaskForm):
    status = SelectField("Status")
