"""Reserva transaccional de solicitudes y coherencia del índice de caja en SQLite."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0009"
down_revision: str | None = "20261130_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.drop_constraint(
            "fk_inventory_movements_company_id_companies", "inventory_movements", type_="foreignkey"
        )
        op.create_foreign_key(
            "fk_inventory_movements_company_id_companies",
            "inventory_movements",
            "companies",
            ["company_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_table(
        "idempotency_requests",
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("operation", sa.String(40), nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("result_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.PrimaryKeyConstraint("company_id", "operation", "key"),
    )
    if op.get_context().dialect.name == "sqlite":
        op.drop_index("uq_cash_sessions_one_open_per_branch", table_name="cash_sessions")
        op.create_index(
            "uq_cash_sessions_one_open_per_branch",
            "cash_sessions",
            ["company_id", "branch_id"],
            unique=True,
            sqlite_where=sa.text("status = 'open'"),
        )


def downgrade() -> None:
    op.drop_table("idempotency_requests")
    if op.get_context().dialect.name == "postgresql":
        op.drop_constraint(
            "fk_inventory_movements_company_id_companies", "inventory_movements", type_="foreignkey"
        )
        op.create_foreign_key(
            "fk_inventory_movements_company_id_companies",
            "inventory_movements",
            "companies",
            ["company_id"],
            ["id"],
        )
