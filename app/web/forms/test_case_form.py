"""Formulários WTForms para Casos de Teste (sem Flask-WTF)."""

from wtforms import Form, StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length


class TestCaseForm(Form):
    """Formulário de criação/edição de caso de teste."""

    title = StringField(
        "Título",
        validators=[
            DataRequired(message="Título é obrigatório"),
            Length(max=200, message="Máximo 200 caracteres"),
        ],
    )
    steps = TextAreaField(
        "Passos",
        validators=[
            DataRequired(message="Passos são obrigatórios"),
            Length(max=65535, message="Máximo 65535 caracteres"),
        ],
    )
    expected_result = TextAreaField(
        "Resultado Esperado",
        validators=[
            DataRequired(message="Resultado esperado é obrigatório"),
            Length(max=65535, message="Máximo 65535 caracteres"),
        ],
    )
    submit = SubmitField("Salvar")