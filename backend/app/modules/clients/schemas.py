import re
from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.schemas import InputModel


def clean_optional(value: str | None) -> str | None:
    return value.strip() or None if value is not None else None


class ClientFields(InputModel):
    document_type: Literal["cedula", "ruc", "passport", "other"] | None = None
    document_number: str | None = Field(default=None, max_length=32)
    full_name: str = Field(min_length=2, max_length=180)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=240)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        result = value.strip()
        if len(result) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return result

    @field_validator("document_number", "phone", "address", mode="before")
    @classmethod
    def clean_text(cls, value: object) -> object:
        return clean_optional(value) if isinstance(value, str) else value

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) and value.strip() else None

    @model_validator(mode="after")
    def validate_document(self) -> Self:
        if self.document_type == "other" and not self.document_number:
            raise ValueError("Ingresa el número de documento para 'Otro documento'")
        if self.document_type == "cedula" and self.document_number and not re.fullmatch(
            r"[0-9]{10}", self.document_number
        ):
            raise ValueError("La cédula debe tener 10 dígitos")
        if self.document_type == "ruc" and self.document_number and not re.fullmatch(
            r"[0-9]{13}", self.document_number
        ):
            raise ValueError("El RUC debe tener 13 dígitos")
        return self


class ClientCreate(ClientFields):
    pass


class ClientUpdate(ClientFields):
    pass


class ClientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: Literal["cedula", "ruc", "passport", "other"] | None
    document_number: str | None
    full_name: str
    email: EmailStr | None
    phone: str | None
    address: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ClientPage(BaseModel):
    items: list[ClientRead]
    total: int
    page: int
    page_size: int
