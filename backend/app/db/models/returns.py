from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CommercialReturn(Base):
    __tablename__ = "commercial_returns"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_commercial_returns_id_company"),
        ForeignKeyConstraint(
            ["sale_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_commercial_returns_sale",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_commercial_returns_purchase",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_commercial_returns_branch",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_commercial_returns_user"),
        CheckConstraint(
            "(sale_id IS NOT NULL AND purchase_id IS NULL) "
            "OR (sale_id IS NULL AND purchase_id IS NOT NULL)",
            name="one_document",
        ),
        CheckConstraint("amount >= 0", name="valid_amount"),
        Index("ix_commercial_returns_company_created", "company_id", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    sale_id: Mapped[UUID | None] = mapped_column(Uuid)
    purchase_id: Mapped[UUID | None] = mapped_column(Uuid)
    reason: Mapped[str] = mapped_column(String(240), nullable=False)
    is_cancellation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CommercialReturnLine(Base):
    __tablename__ = "commercial_return_lines"
    __table_args__ = (
        ForeignKeyConstraint(
            ["return_id", "company_id"],
            ["commercial_returns.id", "commercial_returns.company_id"],
            name="fk_commercial_return_lines_return",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["sale_line_id", "company_id"],
            ["sale_lines.id", "sale_lines.company_id"],
            name="fk_commercial_return_lines_sale",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["purchase_line_id", "company_id"],
            ["purchase_lines.id", "purchase_lines.company_id"],
            name="fk_commercial_return_lines_purchase",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_commercial_return_lines_product",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "(sale_line_id IS NOT NULL AND purchase_line_id IS NULL) "
            "OR (sale_line_id IS NULL AND purchase_line_id IS NOT NULL)",
            name="one_line",
        ),
        CheckConstraint("quantity > 0 AND amount >= 0", name="valid_values"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    return_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    sale_line_id: Mapped[UUID | None] = mapped_column(Uuid)
    purchase_line_id: Mapped[UUID | None] = mapped_column(Uuid)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class DocumentRefund(Base):
    __tablename__ = "document_refunds"
    __table_args__ = (
        ForeignKeyConstraint(
            ["sale_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_document_refunds_sale",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_document_refunds_purchase",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_document_refunds_cash",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_document_refunds_branch",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_document_refunds_user"),
        UniqueConstraint("cash_movement_id", name="uq_document_refunds_cash"),
        CheckConstraint(
            "(sale_id IS NOT NULL AND purchase_id IS NULL) "
            "OR (sale_id IS NULL AND purchase_id IS NOT NULL)",
            name="one_document",
        ),
        CheckConstraint("amount > 0", name="valid_amount"),
        CheckConstraint("method IN ('cash','card','transfer','other')", name="valid_method"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    sale_id: Mapped[UUID | None] = mapped_column(Uuid)
    purchase_id: Mapped[UUID | None] = mapped_column(Uuid)
    cash_movement_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
