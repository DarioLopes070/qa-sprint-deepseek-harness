"""Validação CSRF compartilhada entre blueprints."""

from flask import request, session, abort
import hmac


def validate_csrf() -> None:
    """Valida token CSRF em POST. Levanta 400 se inválido/ausente."""
    if request.method != "POST":
        return

    token = session.get("csrf_token")
    submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")

    if not token or not submitted:
        abort(400, description="Token CSRF inválido ou ausente")

    # hmac.compare_digest exige bytes
    if not hmac.compare_digest(token.encode(), submitted.encode()):
        abort(400, description="Token CSRF inválido ou ausente")