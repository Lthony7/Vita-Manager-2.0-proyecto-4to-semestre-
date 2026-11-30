"""Catálogo de permisos para módulos y administración inicial.

Revision ID: 20261130_0007
Revises: 20261130_0006
"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import context, op

revision: str = "20261130_0007"
down_revision: str | None = "20261130_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PERMISSIONS = (
    ("users:manage", "Gestionar usuarios", "Crear y administrar membresías del comercio."),
    ("roles:manage", "Gestionar roles", "Crear roles y definir permisos comerciales."),
    ("clients:manage", "Gestionar clientes", "Consultar y mantener clientes."),
    ("catalog:manage", "Gestionar catálogo", "Administrar categorías, productos y proveedores."),
    ("inventory:manage", "Gestionar inventario", "Registrar movimientos y consultar kardex."),
    ("sales:manage", "Gestionar ventas", "Registrar ventas, facturas y pagos."),
    ("cash:manage", "Gestionar caja", "Administrar aperturas, movimientos y cierres de caja."),
    ("purchases:manage", "Gestionar compras", "Registrar compras y pagos a proveedores."),
    ("expenses:manage", "Gestionar gastos", "Consultar y registrar gastos."),
    ("reports:read", "Consultar reportes", "Consultar el resumen del comercio."),
)


def upgrade() -> None:
    bind = op.get_bind()
    permission_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("description", sa.String()),
    )
    role_table = sa.table("roles", sa.column("id", sa.Uuid()), sa.column("code", sa.String()))
    role_permission_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )
    permissions = [
        {"id": uuid4(), "code": code, "name": name, "description": description}
        for code, name, description in PERMISSIONS
    ]
    op.bulk_insert(permission_table, permissions)
    if not context.is_offline_mode():
        owner_ids = (
            bind.execute(sa.select(role_table.c.id).where(role_table.c.code == "owner"))
            .scalars()
            .all()
        )
        op.bulk_insert(
            role_permission_table,
            [
                {"role_id": role_id, "permission_id": permission["id"]}
                for role_id in owner_ids
                for permission in permissions
            ],
        )


def downgrade() -> None:
    bind = op.get_bind()
    codes = [code for code, _, _ in PERMISSIONS]
    permissions = sa.table(
        "permissions", sa.column("id", sa.Uuid()), sa.column("code", sa.String())
    )
    role_permissions = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )
    if not context.is_offline_mode():
        permission_ids = (
            bind.execute(sa.select(permissions.c.id).where(permissions.c.code.in_(codes)))
            .scalars()
            .all()
        )
        bind.execute(
            role_permissions.delete().where(role_permissions.c.permission_id.in_(permission_ids))
        )
        bind.execute(permissions.delete().where(permissions.c.code.in_(codes)))
