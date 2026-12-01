from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.schemas import InputModel
from app.modules.catalog.quantities import Quantity


class SaleLineCreate(InputModel):
    product_id: UUID
    quantity: Quantity = Field(gt=0, le=1_000_000, decimal_places=3)


class SaleCreate(InputModel):
    due_date: date | None = None
    branch_id: UUID
    client_id: UUID
    lines: list[SaleLineCreate] = Field(min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("notes", mode="before")
    @classmethod
    def clean_notes(cls, value: object) -> object:
        return value.strip() or None if isinstance(value, str) else value


class SaleLineRead(BaseModel):
    returned_quantity: Quantity
    unit_cost: Decimal | None
    id: UUID
    product_id: UUID
    product_name: str
    quantity: Quantity
    unit_price: Decimal
    line_total: Decimal


class SaleRead(BaseModel):
    due_date: date | None
    net_total: Decimal
    returned_amount: Decimal
    refunded_amount: Decimal
    credit_balance: Decimal
    id: UUID
    code: str
    branch_id: UUID
    client_id: UUID
    client_name: str
    user_id: UUID
    subtotal: Decimal
    tax_total: Decimal
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: str
    notes: str | None
    created_at: datetime
    lines: list[SaleLineRead]


class SaleListItem(BaseModel):
    due_date: date | None
    net_total: Decimal
    returned_amount: Decimal
    refunded_amount: Decimal
    credit_balance: Decimal
    id: UUID
    code: str
    client_id: UUID
    client_name: str
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: str
    created_at: datetime


class SalePaymentCreate(InputModel):
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    method: Literal["cash", "card", "transfer", "other"]


class SalePaymentRead(BaseModel):
    id: UUID
    invoice_id: UUID
    amount: Decimal
    method: str
    created_at: datetime


class PurchaseLineCreate(InputModel):
    product_id: UUID
    quantity: Quantity = Field(gt=0, le=1_000_000, decimal_places=3)
    unit_cost: Decimal = Field(ge=Decimal("0"), max_digits=12, decimal_places=2)


class PurchaseCreate(InputModel):
    due_date: date | None = None
    branch_id: UUID
    supplier_id: UUID
    lines: list[PurchaseLineCreate] = Field(min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("notes", mode="before")
    @classmethod
    def clean_notes(cls, value: object) -> object:
        return value.strip() or None if isinstance(value, str) else value


class PurchaseLineRead(BaseModel):
    returned_quantity: Quantity
    id: UUID
    product_id: UUID
    product_name: str
    quantity: Quantity
    unit_cost: Decimal
    line_total: Decimal


class PurchaseRead(BaseModel):
    due_date: date | None
    net_total: Decimal
    returned_amount: Decimal
    refunded_amount: Decimal
    credit_balance: Decimal
    id: UUID
    code: str
    branch_id: UUID
    supplier_id: UUID
    supplier_name: str
    user_id: UUID
    subtotal: Decimal
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: str
    notes: str | None
    created_at: datetime
    lines: list[PurchaseLineRead]


class PurchaseListItem(BaseModel):
    due_date: date | None
    net_total: Decimal
    returned_amount: Decimal
    refunded_amount: Decimal
    credit_balance: Decimal
    id: UUID
    code: str
    supplier_id: UUID
    supplier_name: str
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: str
    created_at: datetime


class CashSessionOpen(InputModel):
    branch_id: UUID
    opening_cash: Decimal = Field(ge=Decimal("0"), max_digits=12, decimal_places=2)


class CashSessionClose(InputModel):
    closing_note: str | None = Field(default=None, max_length=500)
    counted_cash: Decimal = Field(ge=Decimal("0"), max_digits=12, decimal_places=2)


class CashSessionRead(BaseModel):
    closing_note: str | None
    id: UUID
    branch_id: UUID
    opening_cash: Decimal
    expected_cash: Decimal | None
    counted_cash: Decimal | None
    difference: Decimal | None
    status: str
    opened_at: datetime
    closed_at: datetime | None


class CashMovementCreate(InputModel):
    movement_type: Literal["income", "expense"]
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    description: str = Field(min_length=3, max_length=240)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Describe el movimiento")
        return cleaned


class CashMovementRead(BaseModel):
    source_type: str | None
    source_id: UUID | None
    reversal_of_id: UUID | None
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    movement_type: str
    amount: Decimal
    method: str
    affects_cash: bool
    description: str
    created_at: datetime


class ExpenseCreate(InputModel):
    branch_id: UUID
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=3, max_length=240)
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    payment_method: Literal["cash", "card", "transfer", "other"]
    receipt_reference: str | None = Field(default=None, max_length=100)

    @field_validator("category", "description")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Este campo es obligatorio")
        return cleaned

    @field_validator("receipt_reference", mode="before")
    @classmethod
    def clean_reference(cls, value: object) -> object:
        return value.strip() or None if isinstance(value, str) else value


class ExpenseRead(BaseModel):
    status: str
    id: UUID
    branch_id: UUID
    session_id: UUID
    category: str
    description: str
    amount: Decimal
    payment_method: str
    receipt_reference: str | None
    created_at: datetime
