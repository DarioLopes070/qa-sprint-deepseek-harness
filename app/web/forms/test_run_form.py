"""Formulários WTForms para Execuções de Teste (sem Flask-WTF)."""

from wtforms import Form, SelectField, TextAreaField, DateTimeLocalField
from wtforms.validators import DataRequired, Optional, Length
from wtforms.fields import SelectChoice
from app.models import TestRunStatus


class TestRunForm(Form):
    """Formulário de criação/edição de execução de teste."""

    status = SelectField(
        "Status",
        choices=[
            SelectChoice(value=e.value, label=e.name.capitalize())
            for e in TestRunStatus
        ],
        validators=[DataRequired(message="Status é obrigatório")],
    )
    observation = TextAreaField(
        "Observação",
        validators=[Optional(), Length(max=65535, message="Máximo 65535 caracteres")],
    )
    run_at = DateTimeLocalField(
        "Data/Hora (UTC)",
        validators=[Optional()],
        format="%Y-%m-%dT%H:%M",
    )