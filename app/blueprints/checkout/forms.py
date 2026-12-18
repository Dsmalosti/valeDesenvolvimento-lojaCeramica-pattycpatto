from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length

# [back-01-base-vitrine] mensagens de validação em português (antes: padrão do WTForms, em inglês)
OBRIGATORIO = "Preencha este campo."


class CheckoutForm(FlaskForm):
    name = StringField("Nome completo", validators=[DataRequired(OBRIGATORIO), Length(max=120, message="Use até 120 letras.")])
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email("Confira o e-mail: parece que falta algo.")])
    address = TextAreaField("Endereço de entrega", validators=[DataRequired(OBRIGATORIO)])
