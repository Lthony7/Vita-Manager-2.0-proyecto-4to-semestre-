"""Añade ventas, facturas, pagos y caja.

Revision ID: 20261130_0004
Revises: 20261130_0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0004"
down_revision: str | None = "20261130_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cash_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("opened_by", sa.Uuid(), nullable=False),
        sa.Column("closed_by", sa.Uuid(), nullable=True),
        sa.Column("opening_cash", sa.Numeric(12, 2), nullable=False),
        sa.Column("counted_cash", sa.Numeric(12, 2), nullable=True),
        sa.Column("expected_cash", sa.Numeric(12, 2), nullable=True),
        sa.Column("status", sa.String(12), server_default="open", nullable=False),
        sa.Column(
            "opened_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("opening_cash >= 0", name="ck_cash_sessions_valid_opening_cash"),
        sa.CheckConstraint(
            "counted_cash IS NULL OR counted_cash >= 0", name="ck_cash_sessions_valid_counted_cash"
        ),
        sa.CheckConstraint("status IN ('open', 'closed')", name="ck_cash_sessions_valid_status"),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_cash_sessions_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_cash_sessions_branch_company",
        ),
        sa.ForeignKeyConstraint(
            ["opened_by"], ["users.id"], name="fk_cash_sessions_opened_by_users"
        ),
        sa.ForeignKeyConstraint(
            ["closed_by"], ["users.id"], name="fk_cash_sessions_closed_by_users"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_cash_sessions"),
        sa.UniqueConstraint("id", "company_id", name="uq_cash_sessions_id_company"),
    )
    op.create_index(
        "uq_cash_sessions_one_open_per_branch",
        "cash_sessions",
        ["company_id", "branch_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_table(
        "cash_movements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("movement_type", sa.String(12), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("affects_cash", sa.Boolean(), nullable=False),
        sa.Column("description", sa.String(240), nullable=False),
        sa.Column("source_type", sa.String(24), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("amount > 0", name="ck_cash_movements_valid_amount"),
        sa.CheckConstraint(
            "movement_type IN ('income', 'expense')", name="ck_cash_movements_valid_movement_type"
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_cash_movements_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "company_id"],
            ["cash_sessions.id", "cash_sessions.company_id"],
            ondelete="RESTRICT",
            name="fk_cash_movements_session_company",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_cash_movements_branch_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_cash_movements_user"),
        sa.PrimaryKeyConstraint("id", name="pk_cash_movements"),
        sa.UniqueConstraint("id", "company_id", name="uq_cash_movements_id_company"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_cash_movements_company_idempotency"
        ),
    )
    op.create_index(
        "ix_cash_movements_company_session",
        "cash_movements",
        ["company_id", "session_id", "created_at"],
    )
    op.create_table(
        "sale_invoices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(48), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_total", sa.Numeric(12, 2), server_default="0", nullable=False),
        sa.Column("total", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "subtotal >= 0 AND tax_total >= 0 AND total >= 0", name="ck_sale_invoices_valid_totals"
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'paid', 'void')", name="ck_sale_invoices_valid_status"
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_sale_invoices_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_invoices_branch_company",
        ),
        sa.ForeignKeyConstraint(
            ["client_id", "company_id"],
            ["clients.id", "clients.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_invoices_client_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_sale_invoices_user"),
        sa.PrimaryKeyConstraint("id", name="pk_sale_invoices"),
        sa.UniqueConstraint("id", "company_id", name="uq_sale_invoices_id_company"),
        sa.UniqueConstraint("company_id", "code", name="uq_sale_invoices_company_code"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_sale_invoices_company_idempotency"
        ),
    )
    op.create_index(
        "ix_sale_invoices_company_created", "sale_invoices", ["company_id", "created_at"]
    )
    op.create_table(
        "sale_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("invoice_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("product_name", sa.String(180), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_sale_lines_valid_quantity"),
        sa.CheckConstraint(
            "unit_price >= 0 AND line_total >= 0", name="ck_sale_lines_valid_amounts"
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_lines_invoice_company",
        ),
        sa.ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_lines_product_company",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sale_lines"),
        sa.UniqueConstraint("invoice_id", "product_id", name="uq_sale_lines_invoice_product"),
    )
    op.create_table(
        "sale_payments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("invoice_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("cash_movement_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("amount > 0", name="ck_sale_payments_valid_amount"),
        sa.CheckConstraint(
            "method IN ('cash', 'card', 'transfer', 'other')", name="ck_sale_payments_valid_method"
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_sale_payments_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_payments_invoice_company",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_sale_payments_branch_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_sale_payments_user"),
        sa.ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_sale_payments_cash_movement_company",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sale_payments"),
        sa.UniqueConstraint("cash_movement_id", name="uq_sale_payments_cash_movement"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_sale_payments_company_idempotency"
        ),
    )


def downgrade() -> None:
    op.drop_table("sale_payments")
    op.drop_index("ix_sale_invoices_company_created", table_name="sale_invoices")
    op.drop_table("sale_lines")
    op.drop_table("sale_invoices")
    op.drop_index("ix_cash_movements_company_session", table_name="cash_movements")
    op.drop_table("cash_movements")
    op.drop_index("uq_cash_sessions_one_open_per_branch", table_name="cash_sessions")
    op.drop_table("cash_sessions")
