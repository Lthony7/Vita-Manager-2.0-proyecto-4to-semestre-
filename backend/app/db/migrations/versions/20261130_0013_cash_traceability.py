"""Cierres explicados y anulaciones compensatorias de caja/gastos."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_0013"
down_revision = "20261130_0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cash_sessions", sa.Column("closing_note", sa.String(500), nullable=True))
    with op.batch_alter_table("cash_movements") as batch:
        batch.add_column(sa.Column("reversal_of_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_cash_movements_reversal_company",
            "cash_movements",
            ["reversal_of_id", "company_id"],
            ["id", "company_id"],
            ondelete="RESTRICT",
        )
        batch.create_unique_constraint("uq_cash_movements_reversal", ["reversal_of_id"])
    with op.batch_alter_table("expenses") as batch:
        batch.add_column(
            sa.Column("status", sa.String(16), nullable=False, server_default="posted")
        )
        batch.create_check_constraint(
            op.f("ck_expenses_valid_status"), "status IN ('posted', 'void')"
        )


def downgrade() -> None:
    raise RuntimeError("Conservar trazabilidad financiera; restaurar respaldo para revertir.")
