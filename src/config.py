import os
from typing import Optional, List
from pydantic import validator
from pydantic_settings import BaseSettings
import warnings

class Settings(BaseSettings):
    # Database - will be loaded from environment or .env file
    database_url: str = "sqlite:///./palm_plantation.db"

    # AI
    ai_provider: str = "openai"  # Options: openai, qroq, gemini, groq
    openai_api_key: Optional[str] = None  # For backward compatibility
    qroq_api_key: Optional[str] = None
    qroq_api_base: Optional[str] = None
    gemini_api_key: Optional[str] = None  # For Google Gemini support
    groq_api_key: Optional[str] = None  # For Groq API support

    # Vector Database (Qdrant)
    qdrant_url: Optional[str] = None
    qdrant_api_key: Optional[str] = None

    # Application
    debug: bool = False
    secret_key: str = "change-this-in-production-please"

    # Security - CORS origins (comma-separated in environment)
    cors_origins_str: str = "http://localhost:3000,http://localhost:8000"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "env_file_encoding": 'utf-8'
    }

    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from string"""
        return [origin.strip() for origin in self.cors_origins_str.split(",")]

    @validator('secret_key')
    def validate_secret_key(cls, v):
        """Validate that secret key has been changed from default"""
        if v in ["change-this-in-production-please", "your-secret-key-change-in-production"]:
            warnings.warn(
                "SECURITY WARNING: Using default secret key. "
                "Please set a secure SECRET_KEY environment variable in production!",
                UserWarning,
                stacklevel=2
            )
        return v

    @validator('database_url')
    def validate_database_url(cls, v):
        """Validate database URL format"""
        if v.startswith("sqlite:///") and "test" not in v:
            warnings.warn(
                "Using SQLite database. Consider PostgreSQL for production use.",
                UserWarning
            )
        return v

settings = Settings()