from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.schemas import InputModel


class TokenRequest(InputModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)
    membership_id: UUID | None = None

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class MembershipOption(BaseModel):
    membership_id: UUID
    company_id: UUID
    company_name: str


class TenantProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    email: EmailStr
    full_name: str
    membership_id: UUID
    company_id: UUID
    company_name: str
    role_codes: list[str]
    permissions: list[str]
    branch_ids: list[UUID]
    subscription_status: str = "unsubscribed"
    features: list[str] | None = None


class InitialOwner(InputModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=180)
    password: str = Field(min_length=12, max_length=256)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("full_name")
    @classmethod
    def trim_full_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return normalized


class InitialSetupRequest(InputModel):
    setup_key: str = Field(min_length=32, max_length=256)
    company_name: str = Field(min_length=2, max_length=180)
    branch_name: str = Field(min_length=2, max_length=160)
    branch_code: str = Field(min_length=1, max_length=40)
    owners: tuple[InitialOwner, InitialOwner, InitialOwner]

    @field_validator("company_name", "branch_name", "branch_code")
    @classmethod
    def trim_fields(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Este campo es obligatorio")
        return normalized


class InitialSetupStatus(BaseModel):
    available: bool


class InitialSetupResponse(BaseModel):
    message: str


class MembershipCreate(InputModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=180)
    password: str = Field(min_length=12, max_length=256)
    role_ids: list[UUID] = Field(min_length=1, max_length=10)
    branch_ids: list[UUID] = Field(min_length=1, max_length=50)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("full_name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return normalized


class MembershipUpdate(InputModel):
    status: Literal["active", "suspended"] | None = None
    role_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=10)
    branch_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=50)


class RoleCreate(InputModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    permission_codes: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        if len(value.strip()) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return value.strip()


class RoleUpdate(RoleCreate):
    pass
