from flask_wtf import FlaskForm
from wtforms import SelectField, StringField  # [back-16-endereco-e-previa] antes: StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional, Regexp

# [back-01-base-vitrine] mensagens de validação em português (antes: padrão do WTForms, em inglês)
OBRIGATORIO = "Preencha este campo."


# [back-16-endereco-e-previa] estados para a lista do endereço
ESTADOS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
           "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]


def _limpa(valor):
    """Tira espaços e quebras de linha sobrando, para o endereço sair certo na etiqueta."""
    return " ".join(valor.split()) if valor else valor


class CheckoutForm(FlaskForm):
    name = StringField("Nome completo", validators=[DataRequired(OBRIGATORIO), Length(max=120, message="Use até 120 letras.")])
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email("Confira o e-mail: parece que falta algo.")])
    # [back-16-endereco-e-previa] antes: um campo só, address = TextAreaField("Endereço de entrega").
    # A cliente podia esquecer o número ou o CEP. Agora cada parte tem o seu campo, e o CEP preenche
    # rua, bairro, cidade e estado (main.js, com o ViaCEP). O servidor confere tudo de novo.
    cep = StringField("CEP", filters=[_limpa], validators=[
        DataRequired(OBRIGATORIO), Regexp(r"^\d{5}-?\d{3}$", message="O CEP tem 8 números.")])
    street = StringField("Rua", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=150, message="Use até 150 letras.")])
    number = StringField("Número", filters=[_limpa], validators=[DataRequired("Sem número? Escreva s/n."), Length(max=10, message="Use até 10 letras.")])
    complement = StringField("Complemento", filters=[_limpa], validators=[Optional(), Length(max=80, message="Use até 80 letras.")])
    district = StringField("Bairro", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=80, message="Use até 80 letras.")])
    city = StringField("Cidade", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=80, message="Use até 80 letras.")])
    state = SelectField("Estado", choices=[("", "Escolha")] + [(uf, uf) for uf in ESTADOS],
                        validators=[DataRequired("Escolha o estado.")])

    @property
    def endereco(self) -> str:
        """Junta os campos no texto guardado em Order.shipping_address (a coluna não mudou)."""
        rua = f"{self.street.data}, {self.number.data}"
        if self.complement.data:
            rua += f", {self.complement.data}"
        numeros = self.cep.data.replace("-", "")
        return (f"{rua}\n{self.district.data}\n{self.city.data} - {self.state.data}\n"
                f"CEP {numeros[:5]}-{numeros[5:]}")
