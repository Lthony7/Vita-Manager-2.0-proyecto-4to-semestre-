"""Cantidades fraccionarias y valoración por sucursal sin inventar costos históricos."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_0012"
down_revision = "20261130_0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "products",
        sa.Column("allow_fractional", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    for table, column in (
        ("products", "minimum_stock"),
        ("inventory_movements", "quantity_delta"),
        ("sale_lines", "quantity"),
        ("purchase_lines", "quantity"),
    ):
        with op.batch_alter_table(table) as batch:
            batch.alter_column(
                column, existing_type=sa.Integer(), type_=sa.Numeric(18, 3), existing_nullable=False
            )
    if op.get_bind().dialect.name == "sqlite":
        # SQLite batch recreation cannot reflect expression indexes.
        op.create_index(
            "uq_products_company_sku_normalized",
            "products",
            ["company_id", sa.text("lower(trim(sku))")],
            unique=True,
        )
    op.add_column("inventory_movements", sa.Column("unit_cost", sa.Numeric(18, 6), nullable=True))
    op.add_column("sale_lines", sa.Column("unit_cost", sa.Numeric(18, 6), nullable=True))
    op.create_table(
        "inventory_positions",
        sa.Column("company_id", sa.Uuid(), primary_key=True),
        sa.Column("branch_id", sa.Uuid(), primary_key=True),
        sa.Column("product_id", sa.Uuid(), primary_key=True),
        sa.Column("minimum_stock", sa.Numeric(18, 3), nullable=True),
        sa.Column("average_cost", sa.Numeric(18, 6), nullable=True),
        sa.ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_inventory_positions_product_company",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_inventory_positions_branch_company",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "minimum_stock IS NULL OR minimum_stock >= 0",
            name=op.f("ck_inventory_positions_valid_minimum_stock"),
        ),
        sa.CheckConstraint(
            "average_cost IS NULL OR average_cost >= 0",
            name=op.f("ck_inventory_positions_valid_average_cost"),
        ),
    )


def downgrade() -> None:
    # Casting fractional quantities back to integers destroys history. Restore a backup instead.
    raise RuntimeError("La migración de cantidades no admite downgrade destructivo.")
