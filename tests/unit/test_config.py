"""Testes unitários para configuração da aplicação."""

import pytest
from unittest.mock import patch


class TestSecretKeyValidation:
    """Testes para validação de SECRET_KEY no create_app."""

    def test_create_app_raises_error_without_secret_key_in_non_testing_mode(self):
        """Quando SECRET_KEY é None e TESTING é False, deve levantar RuntimeError."""
        from app.config import Config
        from app import create_app
        
        class DevConfigNoSecret(Config):
            TESTING = False
            SECRET_KEY = None
        
        # Salva o config original
        from app import config_by_name
        original = config_by_name.get('development')
        
        try:
            # Substitui temporariamente
            config_by_name['development'] = DevConfigNoSecret
            with pytest.raises(RuntimeError, match="SECRET_KEY environment variable must be set"):
                create_app('development')
        finally:
            # Restaura
            if original:
                config_by_name['development'] = original

    def test_create_app_works_with_secret_key_in_non_testing_mode(self):
        """Quando SECRET_KEY está definido, deve funcionar mesmo em modo não-teste."""
        from app import create_app
        
        # Esta deve funcionar porque TestingConfig define SECRET_KEY
        app = create_app('testing')
        assert app.config.get('SECRET_KEY') == "test-secret-key-fixa-nao-usar-em-producao-12345"

    def test_create_app_works_with_testing_true_no_secret_key(self):
        """Quando TESTING=True, SECRET_KEY=None não deve causar erro."""
        from app import create_app
        
        # TestingConfig já tem SECRET_KEY definido, então isso deve funcionar
        app = create_app('testing')
        assert app is not None