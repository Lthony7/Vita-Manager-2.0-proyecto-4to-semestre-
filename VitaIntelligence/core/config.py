"""Configuración por entorno usando Pydantic Settings."""

from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    """Configuración principal cargada desde variables de entorno."""

    # API
    PROJECT_NAME: str = "Vita Intelligence"
    API_V1_STR: str = "/api/v1"
    BACKEND_CORS_ORIGINS: list = ["https://app.traceflow.com", "http://localhost:3000"]

    # Base de datos
    DATABASE_URL: str
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # TraceFlow (validación de tokens)
    TRACEFLOW_API_BASE_URL: str = "https://api.traceflow.com"
    TRACEFLOW_JWT_PUBLIC_KEY: str
    TRACEFLOW_API_TIMEOUT: int = 30

    # Entorno
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    LOG_LEVEL: str = "INFO"

    # IA / LLM
    OLLAMA_HOST: str = "http://host.docker.internal:11434"
    OLLAMA_DEFAULT_MODEL: str = "llama3.2"
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Timeouts y configs
    AI_REQUEST_TIMEOUT: int = 60
    MAX_RETRIES: int = 3

    class Config:
        # Cargar desde .env
        env_file = ".env"
        env_file_encoding = "utf-8"


# Instancia global de configuración
settings = Settings()