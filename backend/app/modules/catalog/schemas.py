from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


def clean_optional(value: str | None) -> str | None:
    return value.strip() or None if value is not None else None


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return normalized


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    is_active: bool


class SupplierWrite(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    tax_id: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=240)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return normalized

    @field_validator("tax_id", "phone", "address", mode="before")
    @classmethod
    def clean_text(cls, value: object) -> object:
        return clean_optional(value) if isinstance(value, str) else value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) and value.strip() else None


class SupplierRead(SupplierWrite):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool
    created_at: datetime


class ProductWrite(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    sku: str | None = Field(default=None, max_length=60)
    category_id: UUID | None = None
    supplier_id: UUID | None = None
    unit: str = Field(default="Unidad", min_length=1, max_length=30)
    sale_price: Decimal = Field(ge=Decimal("0"), max_digits=12, decimal_places=2)
    cost_price: Decimal = Field(
        default=Decimal("0"), ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    minimum_stock: int = Field(default=0, ge=0, le=2_147_483_647)

    @field_validator("name", "unit")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Este campo no puede estar vacío")
        return normalized

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_sku(cls, value: object) -> object:
        return clean_optional(value) if isinstance(value, str) else value


class ProductRead(BaseModel):
    id: UUID
    sku: str | None
    name: str
    unit: str
    category_id: UUID | None
    category_name: str | None
    supplier_id: UUID | None
    supplier_name: str | None
    sale_price: Decimal
    cost_price: Decimal
    minimum_stock: int
    stock: int
    is_active: bool
    created_at: datetime


class InventoryMovementCreate(BaseModel):
    branch_id: UUID
    movement_type: Literal["entry", "exit", "adjustment"]
    quantity_delta: int = Field(ge=-2_147_483_647, le=2_147_483_647)
    reason: str = Field(min_length=3, max_length=240)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_direction(self) -> "InventoryMovementCreate":
        if self.quantity_delta == 0:
            raise ValueError("El movimiento debe cambiar las existencias")
        if self.movement_type == "entry" and self.quantity_delta < 1:
            raise ValueError("Una entrada debe incrementar las existencias")
        if self.movement_type == "exit" and self.quantity_delta > -1:
            raise ValueError("Una salida debe reducir las existencias")
        return self


class InventoryMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    branch_id: UUID
    product_id: UUID
    movement_type: str
    quantity_delta: int
    reason: str
    created_at: datetime
