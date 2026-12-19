from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, MultipleFileField  # [back-03-fotos-e-medidas] antes: FileField (uma foto só)
from wtforms import (BooleanField, DateField, DecimalField, IntegerField, SelectField,  # [back-12-promocoes] + DateField
                     SelectMultipleField, StringField, TextAreaField)  # [back-12-promocoes] + SelectMultipleField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError  # [back-10-categorias] + Length  [back-12-promocoes] + ValidationError


class ProductForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired("Dê um nome à peça.")])  # [back-01-base-vitrine] mensagem em português (antes: padrão em inglês)
    description = TextAreaField("Descrição")
    price = DecimalField("Preço (R$)", places=2, validators=[DataRequired("Informe o preço."), NumberRange(min=0, message="O preço não pode ser negativo.")])  # [back-01-base-vitrine] mensagens em português
    stock = IntegerField("Estoque", default=0, validators=[NumberRange(min=0, message="O estoque não pode ser negativo.")])  # [back-01-base-vitrine] mensagem em português
    category_id = SelectField("Categoria", coerce=int, validators=[Optional()])
    # [back-03-fotos-e-medidas] antes: image = FileField("Imagem", ...), uma foto só.
    # Agora "fotos" recebe várias fotos de uma vez; as que já existem ficam na galeria.
    # (Não se chama "images" para não misturar com product.images ao carregar a peça no formulário.)
    fotos = MultipleFileField("Fotos", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Envie fotos em JPG, PNG ou WebP.")])
    # [back-03-fotos-e-medidas] novo: peso e medidas da peça embalada (para o frete). Opcionais.
    weight_g = IntegerField("Peso (g)", validators=[Optional(), NumberRange(min=1, max=30000, message="Informe o peso em gramas, entre 1 e 30.000.")])
    height_cm = IntegerField("Altura (cm)", validators=[Optional(), NumberRange(min=1, max=150, message="Informe a altura em centímetros, entre 1 e 150.")])
    width_cm = IntegerField("Largura (cm)", validators=[Optional(), NumberRange(min=1, max=150, message="Informe a largura em centímetros, entre 1 e 150.")])
    length_cm = IntegerField("Comprimento (cm)", validators=[Optional(), NumberRange(min=1, max=150, message="Informe o comprimento em centímetros, entre 1 e 150.")])
    is_active = BooleanField("Ativo", default=True)


class CategoryForm(FlaskForm):
    # [back-01-base-vitrine] mensagem em português (antes: padrão em inglês)
    # [back-10-categorias] + limite de 80 letras, o tamanho da coluna no banco
    name = StringField("Nome", validators=[DataRequired("Dê um nome à categoria."), Length(max=80, message="Use até 80 letras.")])


# [back-10-categorias] novo: excluir uma categoria, escolhendo para onde vão as peças dela.
class CategoryDeleteForm(FlaskForm):
    destino = SelectField("As peças dela vão para", coerce=int)


# [back-12-promocoes] novo: criar e editar uma promoção.
class PromotionForm(FlaskForm):
    name = StringField("Nome da promoção", validators=[DataRequired("Dê um nome à promoção."), Length(max=80, message="Use até 80 letras.")])
    percent = IntegerField("Desconto (%)", validators=[DataRequired("Informe o desconto, de 1 a 90."), NumberRange(min=1, max=90, message="O desconto vai de 1 a 90%%.")])  # %% vira %: o WTForms formata a mensagem
    starts_on = DateField("Começa em", validators=[DataRequired("Escolha o dia em que começa.")])
    ends_on = DateField("Vale até", validators=[DataRequired("Escolha o último dia.")])
    product_ids = SelectMultipleField("Peças", coerce=int, validators=[DataRequired("Marque pelo menos uma peça.")])

    def validate_ends_on(self, field):
        if self.starts_on.data and field.data < self.starts_on.data:
            raise ValidationError("O último dia não pode ser antes do começo.")


class OrderStatusForm(FlaskForm):
    status = SelectField("Status")
