from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SaleInvoice(Base):
    __tablename__ = "sale_invoices"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_sale_invoices_id_company"),
        UniqueConstraint("company_id", "code", name="uq_sale_invoices_company_code"),
        UniqueConstraint(
            "company_id", "idempotency_key", name="uq_sale_invoices_company_idempotency"
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_sale_invoices_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["client_id", "company_id"],
            ["clients.id", "clients.company_id"],
            name="fk_sale_invoices_client_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_sale_invoices_user"),
        CheckConstraint("subtotal >= 0 AND tax_total >= 0 AND total >= 0", name="valid_totals"),
        CheckConstraint("status IN ('pending', 'paid', 'void')", name="valid_status"),
        Index("ix_sale_invoices_company_created", "company_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    client_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    due_date: Mapped[date | None] = mapped_column(Date)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tax_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    notes: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class SaleLine(Base):
    __tablename__ = "sale_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_sale_lines_id_company"),
        ForeignKeyConstraint(
            ["invoice_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_sale_lines_invoice_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_sale_lines_product_company",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("invoice_id", "product_id", name="uq_sale_lines_invoice_product"),
        CheckConstraint("quantity > 0", name="valid_quantity"),
        CheckConstraint("unit_price >= 0 AND line_total >= 0", name="valid_amounts"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    invoice_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class CashSession(Base):
    __tablename__ = "cash_sessions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_cash_sessions_id_company"),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_cash_sessions_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["opened_by"], ["users.id"], name="fk_cash_sessions_opened_by_users"),
        ForeignKeyConstraint(["closed_by"], ["users.id"], name="fk_cash_sessions_closed_by_users"),
        CheckConstraint("opening_cash >= 0", name="valid_opening_cash"),
        CheckConstraint("counted_cash IS NULL OR counted_cash >= 0", name="valid_counted_cash"),
        CheckConstraint("status IN ('open', 'closed')", name="valid_status"),
        Index(
            "uq_cash_sessions_one_open_per_branch",
            "company_id",
            "branch_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
            sqlite_where=text("status = 'open'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    opened_by: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    closed_by: Mapped[UUID | None] = mapped_column(Uuid)
    closing_note: Mapped[str | None] = mapped_column(String(500))
    opening_cash: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    counted_cash: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    expected_cash: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="open")
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CashMovement(Base):
    __tablename__ = "cash_movements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["reversal_of_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_cash_movements_reversal_company",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("reversal_of_id", name="uq_cash_movements_reversal"),
        UniqueConstraint("id", "company_id", name="uq_cash_movements_id_company"),
        ForeignKeyConstraint(
            ["session_id", "company_id"],
            ["cash_sessions.id", "cash_sessions.company_id"],
            name="fk_cash_movements_session_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_cash_movements_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_cash_movements_user"),
        CheckConstraint("amount > 0", name="valid_amount"),
        CheckConstraint("movement_type IN ('income', 'expense')", name="valid_movement_type"),
        UniqueConstraint(
            "company_id", "idempotency_key", name="uq_cash_movements_company_idempotency"
        ),
        Index("ix_cash_movements_company_session", "company_id", "session_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    session_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    movement_type: Mapped[str] = mapped_column(String(12), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    affects_cash: Mapped[bool] = mapped_column(Boolean, nullable=False)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    reversal_of_id: Mapped[UUID | None] = mapped_column(Uuid)
    source_type: Mapped[str | None] = mapped_column(String(24))
    source_id: Mapped[UUID | None] = mapped_column(Uuid)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SalePayment(Base):
    __tablename__ = "sale_payments"
    __table_args__ = (
        ForeignKeyConstraint(
            ["invoice_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_sale_payments_invoice_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_sale_payments_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_sale_payments_user"),
        ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_sale_payments_cash_movement_company",
        ),
        UniqueConstraint("cash_movement_id", name="uq_sale_payments_cash_movement"),
        CheckConstraint("amount > 0", name="valid_amount"),
        CheckConstraint("method IN ('cash', 'card', 'transfer', 'other')", name="valid_method"),
        UniqueConstraint(
            "company_id", "idempotency_key", name="uq_sale_payments_company_idempotency"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    invoice_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    cash_movement_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Purchase(Base):
    __tablename__ = "purchases"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_purchases_id_company"),
        UniqueConstraint("company_id", "code", name="uq_purchases_company_code"),
        UniqueConstraint("company_id", "idempotency_key", name="uq_purchases_company_idempotency"),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_purchases_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["supplier_id", "company_id"],
            ["suppliers.id", "suppliers.company_id"],
            name="fk_purchases_supplier_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_purchases_user"),
        CheckConstraint("subtotal >= 0 AND total >= 0", name="valid_totals"),
        CheckConstraint("status IN ('pending', 'paid', 'void')", name="valid_status"),
        Index("ix_purchases_company_created", "company_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    supplier_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    due_date: Mapped[date | None] = mapped_column(Date)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    notes: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class PurchaseLine(Base):
    __tablename__ = "purchase_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_purchase_lines_id_company"),
        ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_purchase_lines_purchase_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_purchase_lines_product_company",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("purchase_id", "product_id", name="uq_purchase_lines_purchase_product"),
        CheckConstraint("quantity > 0", name="valid_quantity"),
        CheckConstraint("unit_cost >= 0 AND line_total >= 0", name="valid_amounts"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    purchase_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class PurchasePayment(Base):
    __tablename__ = "purchase_payments"
    __table_args__ = (
        ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_purchase_payments_purchase_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_purchase_payments_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_purchase_payments_user"),
        ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_purchase_payments_cash_movement_company",
        ),
        UniqueConstraint("cash_movement_id", name="uq_purchase_payments_cash_movement"),
        CheckConstraint("amount > 0", name="valid_amount"),
        CheckConstraint("method IN ('cash', 'card', 'transfer', 'other')", name="valid_method"),
        UniqueConstraint(
            "company_id", "idempotency_key", name="uq_purchase_payments_company_idempotency"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    purchase_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    cash_movement_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("status IN ('posted', 'void')", name="valid_status"),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_expenses_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["session_id", "company_id"],
            ["cash_sessions.id", "cash_sessions.company_id"],
            name="fk_expenses_session_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_expenses_user"),
        ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_expenses_cash_movement",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount > 0", name="valid_amount"),
        CheckConstraint(
            "payment_method IN ('cash', 'card', 'transfer', 'other')", name="valid_method"
        ),
        UniqueConstraint("company_id", "idempotency_key", name="uq_expenses_company_idempotency"),
        UniqueConstraint("cash_movement_id", name="uq_expenses_cash_movement"),
        Index("ix_expenses_company_created", "company_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    session_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    cash_movement_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="posted", server_default="posted", nullable=False
    )
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(16), nullable=False)
    receipt_reference: Mapped[str | None] = mapped_column(String(100))
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
