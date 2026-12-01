"""Devoluciones y reembolsos trazables con vencimientos de documentos."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_0014"
down_revision = "20261130_0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("sale_invoices", "purchases"):
        op.add_column(table, sa.Column("due_date", sa.Date(), nullable=True))
    for table in ("sale_lines", "purchase_lines"):
        with op.batch_alter_table(table) as batch:
            batch.create_unique_constraint(f"uq_{table}_id_company", ["id", "company_id"])
    op.create_table(
        "commercial_returns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("sale_id", sa.Uuid(), nullable=True),
        sa.Column("purchase_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=240), nullable=False),
        sa.Column("is_cancellation", sa.Boolean(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(sale_id IS NOT NULL AND purchase_id IS NULL) "
            "OR (sale_id IS NULL AND purchase_id IS NOT NULL)",
            name=op.f("ck_commercial_returns_one_document"),
        ),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_commercial_returns_valid_amount")),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_commercial_returns_branch",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_commercial_returns_purchase",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sale_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_commercial_returns_sale",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_commercial_returns_user"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_commercial_returns")),
        sa.UniqueConstraint("id", "company_id", name="uq_commercial_returns_id_company"),
    )
    op.create_index(
        "ix_commercial_returns_company_created",
        "commercial_returns",
        ["company_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "commercial_return_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("return_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("sale_line_id", sa.Uuid(), nullable=True),
        sa.Column("purchase_line_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=3), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.CheckConstraint(
            "(sale_line_id IS NOT NULL AND purchase_line_id IS NULL) "
            "OR (sale_line_id IS NULL AND purchase_line_id IS NOT NULL)",
            name=op.f("ck_commercial_return_lines_one_line"),
        ),
        sa.CheckConstraint(
            "quantity > 0 AND amount >= 0", name=op.f("ck_commercial_return_lines_valid_values")
        ),
        sa.ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_commercial_return_lines_product",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_line_id", "company_id"],
            ["purchase_lines.id", "purchase_lines.company_id"],
            name="fk_commercial_return_lines_purchase",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["return_id", "company_id"],
            ["commercial_returns.id", "commercial_returns.company_id"],
            name="fk_commercial_return_lines_return",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sale_line_id", "company_id"],
            ["sale_lines.id", "sale_lines.company_id"],
            name="fk_commercial_return_lines_sale",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_commercial_return_lines")),
    )
    op.create_table(
        "document_refunds",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("sale_id", sa.Uuid(), nullable=True),
        sa.Column("purchase_id", sa.Uuid(), nullable=True),
        sa.Column("cash_movement_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("method", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "method IN ('cash','card','transfer','other')",
            name=op.f("ck_document_refunds_valid_method"),
        ),
        sa.CheckConstraint(
            "(sale_id IS NOT NULL AND purchase_id IS NULL) "
            "OR (sale_id IS NULL AND purchase_id IS NOT NULL)",
            name=op.f("ck_document_refunds_one_document"),
        ),
        sa.CheckConstraint("amount > 0", name=op.f("ck_document_refunds_valid_amount")),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_document_refunds_branch",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            name="fk_document_refunds_cash",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_id", "company_id"],
            ["purchases.id", "purchases.company_id"],
            name="fk_document_refunds_purchase",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sale_id", "company_id"],
            ["sale_invoices.id", "sale_invoices.company_id"],
            name="fk_document_refunds_sale",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_document_refunds_user"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_refunds")),
        sa.UniqueConstraint("cash_movement_id", name="uq_document_refunds_cash"),
    )


def downgrade() -> None:
    raise RuntimeError("No eliminar documentos de devolución ni reembolsos históricos.")
