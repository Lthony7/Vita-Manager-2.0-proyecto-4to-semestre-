"""Añade proveedores, catálogo de productos y kardex por sucursal.

Revision ID: 20261130_0003
Revises: 20261130_0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0003"
down_revision: str | None = "20261130_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "product_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_product_categories_company_id_companies",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_product_categories"),
        sa.UniqueConstraint("id", "company_id", name="uq_product_categories_id_company"),
        sa.UniqueConstraint("company_id", "name", name="uq_product_categories_company_name"),
    )
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("tax_id", sa.String(length=20), nullable=True),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("address", sa.String(length=240), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_suppliers_company_id_companies",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_suppliers"),
        sa.UniqueConstraint("id", "company_id", name="uq_suppliers_id_company"),
        sa.UniqueConstraint("company_id", "tax_id", name="uq_suppliers_company_tax_id"),
    )
    op.create_index("ix_suppliers_company_name", "suppliers", ["company_id", "name"])
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=True),
        sa.Column("supplier_id", sa.Uuid(), nullable=True),
        sa.Column("sku", sa.String(length=60), nullable=True),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("unit", sa.String(length=30), server_default="Unidad", nullable=False),
        sa.Column("sale_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "cost_price", sa.Numeric(precision=12, scale=2), server_default="0", nullable=False
        ),
        sa.Column("minimum_stock", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("sale_price >= 0", name="ck_products_valid_sale_price"),
        sa.CheckConstraint("cost_price >= 0", name="ck_products_valid_cost_price"),
        sa.CheckConstraint("minimum_stock >= 0", name="ck_products_valid_minimum_stock"),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["companies.id"],
            ondelete="RESTRICT",
            name="fk_products_company_id_companies",
        ),
        sa.ForeignKeyConstraint(
            ["category_id", "company_id"],
            ["product_categories.id", "product_categories.company_id"],
            ondelete="RESTRICT",
            name="fk_products_category_company",
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id", "company_id"],
            ["suppliers.id", "suppliers.company_id"],
            ondelete="RESTRICT",
            name="fk_products_supplier_company",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_products"),
        sa.UniqueConstraint("id", "company_id", name="uq_products_id_company"),
        sa.UniqueConstraint("company_id", "sku", name="uq_products_company_sku"),
    )
    op.create_index("ix_products_company_name", "products", ["company_id", "name"])
    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("movement_type", sa.String(length=20), nullable=False),
        sa.Column("quantity_delta", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=240), nullable=False),
        sa.Column("source_type", sa.String(length=24), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("reversal_of_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "quantity_delta <> 0", name="ck_inventory_movements_nonzero_quantity_delta"
        ),
        sa.CheckConstraint(
            "movement_type IN ('entry', 'exit', 'adjustment')",
            name="ck_inventory_movements_valid_movement_type",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"], name="fk_inventory_movements_company_id_companies"
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            ondelete="RESTRICT",
            name="fk_inventory_movements_branch_company",
        ),
        sa.ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            ondelete="RESTRICT",
            name="fk_inventory_movements_product_company",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_inventory_movements_user"),
        sa.ForeignKeyConstraint(
            ["reversal_of_id"],
            ["inventory_movements.id"],
            ondelete="RESTRICT",
            name="fk_inventory_movements_reversal_of_id_inventory_movements",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inventory_movements"),
        sa.UniqueConstraint("reversal_of_id", name="uq_inventory_movements_reversal"),
    )
    op.create_index(
        "ix_inventory_movements_company_product",
        "inventory_movements",
        ["company_id", "product_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_inventory_movements_company_product", table_name="inventory_movements")
    op.drop_table("inventory_movements")
    op.drop_index("ix_products_company_name", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_suppliers_company_name", table_name="suppliers")
    op.drop_table("suppliers")
    op.drop_table("product_categories")
