"""Conserva el tipo de identificación de clientes nuevos sin inferir registros previos."""

import sqlalchemy as sa
from alembic import op

revision = "20261204_0017"
down_revision = "20261130_0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("clients") as batch:
        batch.add_column(sa.Column("document_type", sa.String(16), nullable=True))
        batch.create_check_constraint(
            "valid_document_type",
            "document_type IS NULL OR document_type IN ('cedula', 'ruc', 'passport', 'other')",
        )
        batch.create_check_constraint(
            "document_type_requires_number",
            "document_type IS NULL OR document_number IS NOT NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("clients") as batch:
        batch.drop_constraint("document_type_requires_number", type_="check")
        batch.drop_constraint("valid_document_type", type_="check")
        batch.drop_column("document_type")
