from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class TokenRequest(BaseModel):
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
