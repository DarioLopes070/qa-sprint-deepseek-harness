import click
from flask.cli import with_appcontext
from app.extensions import db


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """Cria as tabelas do banco de dados (não apaga dados existentes)."""
    # Importa modelos para que sejam registrados no metadata do SQLAlchemy
    import app.models  # noqa: F401
    db.create_all()
    click.echo("Tabelas criadas/verificadas com sucesso.")


def init_app(app) -> None:
    """Registra comandos CLI na aplicação."""
    app.cli.add_command(init_db_command)