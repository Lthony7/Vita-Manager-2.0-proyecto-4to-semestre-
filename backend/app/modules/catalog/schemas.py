from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app.core.schemas import InputModel
from app.modules.catalog.quantities import Quantity


def clean_optional(value: str | None) -> str | None:
    return value.strip() or None if value is not None else None


class CategoryCreate(InputModel):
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


class SupplierWrite(InputModel):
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


class ProductWrite(InputModel):
    name: str = Field(min_length=2, max_length=180)
    sku: str | None = Field(default=None, max_length=60)
    category_id: UUID | None = None
    supplier_id: UUID | None = None
    allow_fractional: bool = False
    unit: str = Field(default="Unidad", min_length=1, max_length=30)
    sale_price: Decimal = Field(ge=Decimal("0"), max_digits=12, decimal_places=2)
    cost_price: Decimal = Field(
        default=Decimal("0"), ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    minimum_stock: Quantity = Field(default=Decimal("0"), ge=0, le=2_147_483_647, decimal_places=3)

    @field_validator("name", "unit")
    @classmethod
    def normalize_text(cls, value: str, info: ValidationInfo) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Este campo no puede estar vacío")
        if info.field_name == "name" and len(normalized) < 2:
            raise ValueError("El nombre debe tener al menos dos caracteres")
        return normalized

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_sku(cls, value: object) -> object:
        return clean_optional(value) if isinstance(value, str) else value


class ProductRead(BaseModel):
    id: UUID
    sku: str | None
    name: str
    allow_fractional: bool
    unit: str
    category_id: UUID | None
    category_name: str | None
    supplier_id: UUID | None
    supplier_name: str | None
    sale_price: Decimal
    cost_price: Decimal
    minimum_stock: Quantity
    stock: Quantity
    is_active: bool
    created_at: datetime


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    page: int
    page_size: int


class InventoryMovementCreate(InputModel):
    branch_id: UUID
    movement_type: Literal["entry", "exit", "adjustment"]
    quantity_delta: Quantity = Field(ge=-2_147_483_647, le=2_147_483_647, decimal_places=3)
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    reason: str = Field(min_length=3, max_length=240)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        result = value.strip()
        if len(result) < 3:
            raise ValueError("Describe el motivo del movimiento")
        return result

    @model_validator(mode="after")
    def validate_direction(self) -> "InventoryMovementCreate":
        if self.quantity_delta == 0:
            raise ValueError("El movimiento debe cambiar las existencias")
        if self.movement_type == "entry" and self.quantity_delta <= 0:
            raise ValueError("Una entrada debe incrementar las existencias")
        if self.movement_type == "exit" and self.quantity_delta >= 0:
            raise ValueError("Una salida debe reducir las existencias")
        return self


class InventoryMovementRead(BaseModel):
    unit_cost: Decimal | None
    source_type: str | None
    source_id: UUID | None
    user_id: UUID
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    branch_id: UUID
    product_id: UUID
    movement_type: str
    quantity_delta: Quantity
    reason: str
    created_at: datetime
