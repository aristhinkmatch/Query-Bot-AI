import pytest
from src.config import Settings

class TestSettings:
    def test_default_settings(self):
        settings = Settings()
        assert settings.database_url == "postgresql://user:password@localhost/querybot"
        assert settings.api_host == "0.0.0.0"
        assert settings.api_port == 8000
        assert settings.debug is False

    def test_env_override(self):
        import os
        os.environ["DATABASE_URL"] = "postgresql://test:test@localhost/testdb"
        os.environ["DEBUG"] = "true"

        settings = Settings()
        assert settings.database_url == "postgresql://test:test@localhost/testdb"
        assert settings.debug is True

        # Clean up
        del os.environ["DATABASE_URL"]
        del os.environ["DEBUG"]