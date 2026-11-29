from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Vita Manager API"
    app_environment: str = "development"
    database_url: str | None = None
    jwt_secret_key: SecretStr | None = None
    initial_admin_setup_key: SecretStr | None = None
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "vita-manager-api"
    access_token_expire_minutes: int = 15
    cors_origins: list[str] = Field(default_factory=list)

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
