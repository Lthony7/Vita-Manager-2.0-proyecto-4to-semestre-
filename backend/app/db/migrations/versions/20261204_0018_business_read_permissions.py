"""Separate client and inventory consultation from changes.

Revision ID: 20261204_0018
Revises: 20261204_0017
"""

from uuid import UUID

import sqlalchemy as sa
from alembic import op

revision = "20261204_0018"
down_revision = "20261204_0017"
branch_labels = None
depends_on = None

CLIENTS_READ_ID = UUID("4deba276-ef64-4f98-b570-817d6f86e45a")
INVENTORY_READ_ID = UUID("790b9115-4ea0-4bd2-a9d4-7b78dcfa540c")


def upgrade() -> None:
    op.bulk_insert(
        sa.table(
            "permissions",
            sa.column("id", sa.Uuid()),
            sa.column("code", sa.String()),
            sa.column("name", sa.String()),
            sa.column("description", sa.String()),
        ),
        [
            {
                "id": CLIENTS_READ_ID,
                "code": "clients:read",
                "name": "Consultar clientes",
                "description": "Ver clientes sin crear, editar ni desactivar registros.",
            },
            {
                "id": INVENTORY_READ_ID,
                "code": "inventory:read",
                "name": "Consultar inventario",
                "description": "Ver existencias y kardex sin registrar movimientos.",
            },
        ],
    )


def downgrade() -> None:
    role_permissions = sa.table("role_permissions", sa.column("permission_id", sa.Uuid()))
    permissions = sa.table("permissions", sa.column("id", sa.Uuid()))
    identifiers = (CLIENTS_READ_ID, INVENTORY_READ_ID)
    op.execute(role_permissions.delete().where(role_permissions.c.permission_id.in_(identifiers)))
    op.execute(permissions.delete().where(permissions.c.id.in_(identifiers)))
