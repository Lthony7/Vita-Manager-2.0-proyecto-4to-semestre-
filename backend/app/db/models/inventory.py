from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Numeric, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class InventoryPosition(Base):
    """Branch settings and valuation; quantities remain derived from the ledger."""

    __tablename__ = "inventory_positions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_inventory_positions_product_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_inventory_positions_branch_company",
            ondelete="RESTRICT",
        ),
        CheckConstraint("minimum_stock IS NULL OR minimum_stock >= 0", name="valid_minimum_stock"),
        CheckConstraint("average_cost IS NULL OR average_cost >= 0", name="valid_average_cost"),
    )
    company_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    branch_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    product_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    minimum_stock: Mapped[Decimal | None] = mapped_column(Numeric(18, 3))
    average_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
