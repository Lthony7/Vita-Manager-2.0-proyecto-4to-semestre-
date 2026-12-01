"""Actualizar a TraceFlow el nombre comercial inicial de la plataforma.

Revision ID: 20261130_0008
Revises: 20261130_0007
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0008"
down_revision: str | None = "20261130_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

companies = sa.table(
    "companies",
    sa.column("legal_name", sa.String),
    sa.column("tax_id", sa.String),
)


def upgrade() -> None:
    op.execute(
        companies.update()
        .where(
            sa.func.lower(sa.func.trim(companies.c.legal_name)).in_(
                ("vita manager", "vita manager 2.0")
            )
        )
        .where(companies.c.tax_id.is_(None))
        .values(legal_name="TraceFlow")
    )


def downgrade() -> None:
    # Se conserva el nombre comercial actualizado para no restaurar una marca retirada.
    pass
