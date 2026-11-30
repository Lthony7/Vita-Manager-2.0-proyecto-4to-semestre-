"""Añade compras y pagos a proveedores.

Revision ID: 20261130_0005
Revises: 20261130_0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0005"
down_revision: str | None = "20261130_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "purchases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(48), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("total", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("subtotal >= 0 AND total >= 0", name="ck_purchases_valid_totals"),
        sa.CheckConstraint(
            "status IN ('pending', 'paid', 'void')", name="ck_purchases_valid_status"
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_purchases_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_purchases_branch_company",
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id", "company_id"],
            ["suppliers.id", "suppliers.company_id"],
            ondelete="RESTRICT",
            name="fk_purchases_supplier_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_purchases_user"),
        sa.PrimaryKeyConstraint("id", name="pk_purchases"),
        sa.UniqueConstraint("id", "company_id", name="uq_purchases_id_company"),
        sa.UniqueConstraint("company_id", "code", name="uq_purchases_company_code"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_purchases_company_idempotency"
        ),
    )
    op.create_index("ix_purchases_company_created", "purchases", ["company_id", "created_at"])
    op.create_table(
        "purchase_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("product_name", sa.String(180), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_lines_valid_quantity"),
        sa.CheckConstraint(
            "unit_cost >= 0 AND line_total >= 0", name="ck_purchase_lines_valid_amounts"
        ),
        sa.ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            ondelete="RESTRICT",
            name="fk_purchase_lines_purchase_company",
        ),
        sa.ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            ondelete="RESTRICT",
            name="fk_purchase_lines_product_company",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_purchase_lines"),
        sa.UniqueConstraint("purchase_id", "product_id", name="uq_purchase_lines_purchase_product"),
    )
    op.create_table(
        "purchase_payments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("cash_movement_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("amount > 0", name="ck_purchase_payments_valid_amount"),
        sa.CheckConstraint(
            "method IN ('cash', 'card', 'transfer', 'other')",
            name="ck_purchase_payments_valid_method",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_purchase_payments_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            ondelete="RESTRICT",
            name="fk_purchase_payments_purchase_company",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_purchase_payments_branch_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_purchase_payments_user"),
        sa.ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_purchase_payments_cash_movement_company",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_purchase_payments"),
        sa.UniqueConstraint("cash_movement_id", name="uq_purchase_payments_cash_movement"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_purchase_payments_company_idempotency"
        ),
    )


def downgrade() -> None:
    op.drop_table("purchase_payments")
    op.drop_table("purchase_lines")
    op.drop_index("ix_purchases_company_created", table_name="purchases")
    op.drop_table("purchases")
