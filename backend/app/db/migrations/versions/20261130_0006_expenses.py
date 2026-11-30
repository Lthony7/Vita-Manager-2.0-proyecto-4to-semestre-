"""Añade registro clasificado de gastos.

Revision ID: 20261130_0006
Revises: 20261130_0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0006"
down_revision: str | None = "20261130_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "expenses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("cash_movement_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("description", sa.String(240), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(16), nullable=False),
        sa.Column("receipt_reference", sa.String(100), nullable=True),
        sa.Column("idempotency_key", sa.String(100), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("amount > 0", name="ck_expenses_valid_amount"),
        sa.CheckConstraint(
            "payment_method IN ('cash', 'card', 'transfer', 'other')",
            name="ck_expenses_valid_method",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_expenses_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_expenses_branch_company",
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "company_id"],
            ["cash_sessions.id", "cash_sessions.company_id"],
            ondelete="RESTRICT",
            name="fk_expenses_session_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_expenses_user"),
        sa.ForeignKeyConstraint(
            ["cash_movement_id", "company_id"],
            ["cash_movements.id", "cash_movements.company_id"],
            ondelete="RESTRICT",
            name="fk_expenses_cash_movement",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_expenses"),
        sa.UniqueConstraint("cash_movement_id", name="uq_expenses_cash_movement"),
        sa.UniqueConstraint(
            "company_id", "idempotency_key", name="uq_expenses_company_idempotency"
        ),
    )
    op.create_index("ix_expenses_company_created", "expenses", ["company_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_expenses_company_created", table_name="expenses")
    op.drop_table("expenses")
