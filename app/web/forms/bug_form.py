"""Formulários WTForms para Bug."""

from wtforms import Form, StringField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Length
from wtforms.fields import SelectChoice
from app.models import BugSeverity, BugStatus


class BugForm(Form):
    title = StringField(
        "Título",
        validators=[
            DataRequired(message="Título é obrigatório"),
            Length(max=200, message="Título não pode exceder 200 caracteres"),
        ],
    )
    description = TextAreaField(
        "Descrição",
        validators=[],
    )
    severity = SelectField(
        "Severidade",
        validators=[DataRequired(message="Severidade é obrigatória")],
        choices=[
            SelectChoice(value=e.value, label=e.name.capitalize())
            for e in BugSeverity
        ],
    )
    status = SelectField(
        "Status",
        validators=[DataRequired(message="Status é obrigatório")],
        choices=[
            SelectChoice(value=e.value, label=e.name.replace("_", " ").capitalize())
            for e in BugStatus
        ],
    )
