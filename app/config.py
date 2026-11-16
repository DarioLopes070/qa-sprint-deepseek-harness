import os
from pathlib import Path


class Config:
    """Configuração base."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///app.db"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False}
    }


class DevelopmentConfig(Config):
    """Configuração de desenvolvimento."""
    DEBUG = True


class TestingConfig(Config):
    """Configuração de testes."""
    TESTING = True
    # SQLite em memória: Flask-SQLAlchemy 3.0+ aplica StaticPool e check_same_thread=False automaticamente
    # create_all/drop_all por teste garante isolamento sem arquivo em disco
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(Config):
    """Configuração de produção."""
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}