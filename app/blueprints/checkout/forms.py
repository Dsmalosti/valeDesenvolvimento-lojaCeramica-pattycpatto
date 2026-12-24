import re

from flask_wtf import FlaskForm
from wtforms import SelectField, StringField  # [back-16-endereco-e-previa] antes: StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional, Regexp, ValidationError

# [back-01-base-vitrine] mensagens de validação em português (antes: padrão do WTForms, em inglês)
OBRIGATORIO = "Preencha este campo."


# [back-16-endereco-e-previa] estados para a lista do endereço
ESTADOS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
           "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]


def _limpa(valor):
    """Tira espaços e quebras de linha sobrando, para o endereço sair certo na etiqueta."""
    return " ".join(valor.split()) if valor else valor


# [back-17-frete-e-dados-de-entrega] novos: guardam só os números, do jeito que a pessoa digitar
def _numeros(valor):
    return re.sub(r"\D", "", valor) if valor else valor


def _celular(valor):
    """Tira o +55 que o preenchimento automático do celular costuma colocar."""
    n = _numeros(valor)
    return n[2:] if n and len(n) in (12, 13) and n.startswith("55") else n


def cpf_valido(n: str) -> bool:
    """Confere os dois últimos números do CPF, que são calculados a partir dos outros nove."""
    if len(n) != 11 or len(set(n)) == 1:
        return False
    for tam in (9, 10):
        soma = sum(int(d) * peso for d, peso in zip(n, range(tam + 1, 1, -1)))
        if int(n[tam]) != soma * 10 % 11 % 10:
            return False
    return True


class CheckoutForm(FlaskForm):
    # [back-23-etiqueta-no-painel] a etiqueta aceita nome com sobrenome até 50 letras, rua até 50 e complemento até 20 (antes: 120, 150 e 80)
    name = StringField("Nome completo", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=50, message="Abrevie: use até 50 letras.")])
    email = StringField("E-mail", validators=[DataRequired(OBRIGATORIO), Email("Confira o e-mail: parece que falta algo.")])
    # [back-17-frete-e-dados-de-entrega] novos: a declaração de conteúdo dos Correios exige o CPF de quem recebe
    cpf = StringField("CPF", filters=[_numeros], validators=[DataRequired(OBRIGATORIO)])
    phone = StringField("Celular com DDD", filters=[_celular], validators=[
        DataRequired(OBRIGATORIO), Regexp(r"^[1-9][1-9](9\d{8}|[2-5]\d{7})$", message="Confira o número, com o DDD.")])
    # [back-17-frete-e-dados-de-entrega] a entrega escolhida. Quem confere se ela existe e quanto custa é o ShippingService.
    shipping = StringField("Entrega", validators=[Optional()])
    # [back-16-endereco-e-previa] antes: um campo só, address = TextAreaField("Endereço de entrega").
    # A cliente podia esquecer o número ou o CEP. Agora cada parte tem o seu campo, e o CEP preenche
    # rua, bairro, cidade e estado (main.js, com o ViaCEP). O servidor confere tudo de novo.
    cep = StringField("CEP", filters=[_limpa], validators=[
        DataRequired(OBRIGATORIO), Regexp(r"^\d{5}-?\d{3}$", message="O CEP tem 8 números.")])
    street = StringField("Rua", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=50, message="Abrevie: use até 50 letras.")])
    number = StringField("Número", filters=[_limpa], validators=[DataRequired("Sem número? Escreva s/n."), Length(max=10, message="Use até 10 letras.")])
    complement = StringField("Complemento", filters=[_limpa], validators=[Optional(), Length(max=20, message="Abrevie: use até 20 letras.")])
    district = StringField("Bairro", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=50, message="Abrevie: use até 50 letras.")])
    city = StringField("Cidade", filters=[_limpa], validators=[DataRequired(OBRIGATORIO), Length(max=50, message="Use até 50 letras.")])
    state = SelectField("Estado", choices=[("", "Escolha")] + [(uf, uf) for uf in ESTADOS],
                        validators=[DataRequired("Escolha o estado.")])

    # [back-17-frete-e-dados-de-entrega]
    def validate_cpf(self, field):
        if not cpf_valido(field.data):
            raise ValidationError("Confira o CPF: algum número não bate.")

    # [back-23-etiqueta-no-painel]
    def validate_name(self, field):
        if len(field.data.split()) < 2:
            raise ValidationError("Escreva nome e sobrenome, como vai na etiqueta.")

    # [back-23-etiqueta-no-painel] novo: o endereço em campos, com os nomes que a SuperFrete usa
    @property
    def destino(self) -> dict:
        return {"address": self.street.data, "number": self.number.data, "complement": self.complement.data or "",
                "district": self.district.data, "city": self.city.data, "state_abbr": self.state.data,
                "postal_code": self.cep.data.replace("-", "")}

    # [back-26-area-da-cliente] novo: o contrário de "destino", para a próxima compra já vir preenchida
    def preencher(self, order) -> None:
        self.name.data, self.cpf.data, self.phone.data = order.customer_name, order.customer_cpf, order.customer_phone
        d = order.ship_to
        if d:
            self.street.data, self.number.data, self.complement.data = d["address"], d["number"], d["complement"]
            self.district.data, self.city.data, self.state.data = d["district"], d["city"], d["state_abbr"]
            self.cep.data = f"{d['postal_code'][:5]}-{d['postal_code'][5:]}"

    @property
    def endereco(self) -> str:
        """Junta os campos no texto guardado em Order.shipping_address (a coluna não mudou)."""
        rua = f"{self.street.data}, {self.number.data}"
        if self.complement.data:
            rua += f", {self.complement.data}"
        numeros = self.cep.data.replace("-", "")
        return (f"{rua}\n{self.district.data}\n{self.city.data} - {self.state.data}\n"
                f"CEP {numeros[:5]}-{numeros[5:]}")
