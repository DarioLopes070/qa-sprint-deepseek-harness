"""Formulários WTForms para Projetos (sem Flask-WTF)."""

from wtforms import Form, StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional


class ProjectForm(Form):
    """Formulário de criação/edição de projeto."""

    name = StringField(
        "Nome",
        validators=[
            DataRequired(message="Nome é obrigatório"),
            Length(max=120, message="Máximo 120 caracteres"),
        ],
    )
    description = TextAreaField(
        "Descrição",
        validators=[
            Optional(),
            Length(max=65535, message="Máximo 65535 caracteres"),
        ],
    )
    submit = SubmitField("Salvar")