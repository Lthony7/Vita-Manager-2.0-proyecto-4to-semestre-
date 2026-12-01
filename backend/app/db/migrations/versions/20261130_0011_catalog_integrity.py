"""Unicidad normalizada y lectura independiente del catálogo."""

from uuid import UUID

import sqlalchemy as sa
from alembic import op

revision = "20261130_0011"
down_revision = "20261130_0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    trim = "btrim" if op.get_bind().dialect.name == "postgresql" else "trim"
    # Existing collisions deliberately abort migration; never merge/delete business records.
    op.create_index(
        "uq_products_company_sku_normalized",
        "products",
        ["company_id", sa.text(f"lower({trim}(sku))")],
        unique=True,
    )
    op.create_index(
        "uq_categories_company_name_normalized",
        "product_categories",
        ["company_id", sa.text(f"lower({trim}(name))")],
        unique=True,
    )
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
                "id": UUID("1306e279-d286-41d0-b56f-a6b11e160611"),
                "code": "catalog:read",
                "name": "Consultar catálogo",
                "description": "Consultar catálogo e historial sin modificarlos.",
            }
        ],
    )


def downgrade() -> None:
    op.drop_index("uq_categories_company_name_normalized", table_name="product_categories")
    op.drop_index("uq_products_company_sku_normalized", table_name="products")
    permission_id = UUID("1306e279-d286-41d0-b56f-a6b11e160611")
    links = sa.table("role_permissions", sa.column("permission_id", sa.Uuid()))
    permissions = sa.table("permissions", sa.column("id", sa.Uuid()))
    op.execute(links.delete().where(links.c.permission_id == permission_id))
    op.execute(permissions.delete().where(permissions.c.id == permission_id))
