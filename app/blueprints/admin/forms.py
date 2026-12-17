from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, DecimalField, IntegerField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, NumberRange, Optional


class ProductForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired()])
    description = TextAreaField("Descrição")
    price = DecimalField("Preço (R$)", places=2, validators=[DataRequired(), NumberRange(min=0)])
    stock = IntegerField("Estoque", default=0, validators=[NumberRange(min=0)])
    category_id = SelectField("Categoria", coerce=int, validators=[Optional()])
    image = FileField("Imagem", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"])])
    is_active = BooleanField("Ativo", default=True)


class CategoryForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired()])


class OrderStatusForm(FlaskForm):
    status = SelectField("Status")
