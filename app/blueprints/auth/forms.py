from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired, Email, Length

# [back-01-base-vitrine] mensagens de validação em português (antes: padrão do WTForms, em inglês)
OBRIGATORIO = "Preencha este campo."
EMAIL_INVALIDO = "Confira o e-mail: parece que falta algo."


class LoginForm(FlaskForm):
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email(EMAIL_INVALIDO)])
    password = PasswordField("Senha", validators=[DataRequired(OBRIGATORIO)])


# [back-25-emails] novos: "Esqueci minha senha"
class ForgotForm(FlaskForm):
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email(EMAIL_INVALIDO)])


class ResetForm(FlaskForm):
    password = PasswordField("Senha nova", validators=[DataRequired(OBRIGATORIO), Length(min=8, message="A senha precisa de pelo menos 8 caracteres.")])


class RegisterForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired(OBRIGATORIO), Length(max=120, message="Use até 120 letras.")])
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email(EMAIL_INVALIDO)])
    password = PasswordField("Senha", validators=[DataRequired(OBRIGATORIO), Length(min=8, message="A senha precisa de pelo menos 8 caracteres.")])
