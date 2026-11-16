import pytest
from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="function")
def app():
    """Cria a aplicação para cada teste (isolamento total)."""
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    """Cliente de teste para requisições HTTP."""
    return app.test_client()


@pytest.fixture(scope="function")
def db(app):
    """Banco de dados com create_all/drop_all por teste (isolamento total)."""
    with app.app_context():
        yield _db