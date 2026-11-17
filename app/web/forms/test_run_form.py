"""Formulários WTForms para Execuções de Teste (sem Flask-WTF)."""

from wtforms import Form, SelectField, TextAreaField, DateTimeLocalField
from wtforms.validators import DataRequired, Optional, Length


class TestRunForm(Form):
    """Formulário de criação/edição de execução de teste."""

    status = SelectField(
        "Status",
        choices=[("passed", "Passed"), ("failed", "Failed"), ("blocked", "Blocked")],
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