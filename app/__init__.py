import os
import sqlite3
from flask import Flask
from app.config import config_by_name
from app.extensions import db
from sqlalchemy import event


def create_app(config_name: str = None) -> Flask:
    """Factory da aplicação Flask."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "default")

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name])

    # Valida SECRET_KEY antes de continuar (fail-fast para dev/prod)
    if not app.config.get('SECRET_KEY'):
        if not app.config.get('TESTING'):
            raise RuntimeError("SECRET_KEY environment variable must be set.")

    # Garante que a pasta instance existe
    os.makedirs(app.instance_path, exist_ok=True)

    # Inicializa extensões
    db.init_app(app)

    # Habilita foreign keys do SQLite na engine da aplicação
    # Registra listener apenas uma vez por engine, dentro do app context
    # Usa flag no app para evitar listeners duplicados em múltiplas chamadas de create_app()
    if not app.config.get("_FK_LISTENER_REGISTERED"):
        with app.app_context():
            @event.listens_for(db.engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                if isinstance(dbapi_connection, sqlite3.Connection):
                    dbapi_connection.execute("PRAGMA foreign_keys=ON")
        app.config["_FK_LISTENER_REGISTERED"] = True

    # Registra comandos CLI
    from app.cli import init_app as init_cli
    init_cli(app)

    # Registra web (blueprints, filtros, CSRF)
    from app.web import init_web
    init_web(app)

    return app