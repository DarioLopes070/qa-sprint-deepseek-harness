"""Pacote Web: blueprints, filtros, CSRF manual."""

from flask import session
import secrets


def init_web(app):
    """Registra blueprints, filtros Jinja e proteção CSRF manual."""
    from app.web.routes.projects import projects_bp
    from app.web.routes.test_cases import test_cases_bp
    from app.web.routes.test_runs import test_runs_bp
    from app.web.routes.bugs import bugs_bp
    from app.web.routes.dashboard import dashboard_bp
    from app.web.filters import fmt_br

    # Filtro de datas UTC -> America/Sao_Paulo
    app.jinja_env.filters["fmt_br"] = fmt_br

    # CSRF token disponível em todos os templates
    @app.context_processor
    def inject_csrf_token():
        def csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_urlsafe(32)
            return session["csrf_token"]

        return dict(csrf_token=csrf_token)

    # Garante token na sessão antes de cada request
    @app.before_request
    def ensure_csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)

    # Registra blueprints
    app.register_blueprint(projects_bp)
    app.register_blueprint(test_cases_bp)
    app.register_blueprint(test_runs_bp)
    app.register_blueprint(bugs_bp)
    app.register_blueprint(dashboard_bp)