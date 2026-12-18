from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "TraceFlow API"
    app_environment: Literal["development", "test", "production"] = "development"
    database_url: str | None = Field(default=None, repr=False)
    jwt_secret_key: SecretStr | None = None
    initial_admin_setup_key: SecretStr | None = None
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = Field(default="traceflow-api", min_length=1)
    jwt_audience: str = Field(default="traceflow-web", min_length=1)
    access_token_expire_minutes: int = Field(default=15, ge=1, le=120)
    cors_origins: list[str] = Field(
        default_factory=lambda: ["https://vita-manager-web.onrender.com"]
    )

    @field_validator("jwt_secret_key", "initial_admin_setup_key", "database_url", mode="before")
    @classmethod
    def empty_optional_configuration(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def validate_production(self) -> "Settings":
        if self.app_environment == "production":
            if not self.database_url or self.jwt_secret_key is None:
                raise ValueError("Producción requiere DATABASE_URL y JWT_SECRET_KEY")
            if not self.database_url.startswith(
                ("postgres://", "postgresql://", "postgresql+psycopg://")
            ):
                raise ValueError("Producción requiere PostgreSQL con Psycopg 3")
            if not self.cors_origins or any(
                not origin.startswith("https://") or "*" in origin for origin in self.cors_origins
            ):
                raise ValueError("Producción requiere orígenes HTTPS explícitos")
        return self

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY debe tener al menos 32 caracteres")
        return value

    @field_validator("initial_admin_setup_key")
    @classmethod
    def validate_initial_admin_setup_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < 32:
            raise ValueError("INITIAL_ADMIN_SETUP_KEY debe tener al menos 32 caracteres")
        return value

    @field_validator("jwt_algorithm")
    @classmethod
    def restrict_jwt_algorithm(cls, value: str) -> str:
        if value != "HS256":
            raise ValueError("Solo se permite HS256 en esta configuración base")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
