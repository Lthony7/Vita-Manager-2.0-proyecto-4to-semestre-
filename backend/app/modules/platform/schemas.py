from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.core.schemas import InputModel

PlatformRole = Literal["administrator", "auditor"]


class PlatformLogin(InputModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class AccessUpdate(InputModel):
    role: PlatformRole
    is_active: bool
    reason: str = Field(min_length=5, max_length=240)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        if len(value.strip()) < 5:
            raise ValueError("Describe el motivo del cambio")
        return value.strip()


class AccessGrant(AccessUpdate):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value
