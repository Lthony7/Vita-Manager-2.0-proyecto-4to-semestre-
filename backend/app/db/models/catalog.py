from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    column,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.expressions import trim_text


class ProductCategory(Base):
    __tablename__ = "product_categories"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_product_categories_id_company"),
        UniqueConstraint("company_id", "name", name="uq_product_categories_company_name"),
        Index(
            "uq_categories_company_name_normalized",
            "company_id",
            func.lower(trim_text(column("name"))),
            unique=True,
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_suppliers_id_company"),
        UniqueConstraint("company_id", "tax_id", name="uq_suppliers_company_tax_id"),
        Index("ix_suppliers_company_name", "company_id", "name"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    tax_id: Mapped[str | None] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(String(240))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_products_id_company"),
        UniqueConstraint("company_id", "sku", name="uq_products_company_sku"),
        Index(
            "uq_products_company_sku_normalized",
            "company_id",
            func.lower(trim_text(column("sku"))),
            unique=True,
        ),
        ForeignKeyConstraint(
            ["category_id", "company_id"],
            ["product_categories.id", "product_categories.company_id"],
            name="fk_products_category_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["supplier_id", "company_id"],
            ["suppliers.id", "suppliers.company_id"],
            name="fk_products_supplier_company",
            ondelete="RESTRICT",
        ),
        CheckConstraint("sale_price >= 0", name="valid_sale_price"),
        CheckConstraint("cost_price >= 0", name="valid_cost_price"),
        CheckConstraint("minimum_stock >= 0", name="valid_minimum_stock"),
        Index("ix_products_company_name", "company_id", "name"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[UUID | None] = mapped_column(Uuid)
    supplier_id: Mapped[UUID | None] = mapped_column(Uuid)
    sku: Mapped[str | None] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    allow_fractional: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="Unidad")
    sale_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    cost_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    minimum_stock: Mapped[Decimal] = mapped_column(
        Numeric(18, 3), nullable=False, default=Decimal("0")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["product_id", "company_id"],
            ["products.id", "products.company_id"],
            name="fk_inventory_movements_product_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["branch_id", "company_id"],
            ["branches.id", "branches.company_id"],
            name="fk_inventory_movements_branch_company",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_inventory_movements_user"),
        CheckConstraint("quantity_delta <> 0", name="nonzero_quantity_delta"),
        CheckConstraint(
            "movement_type IN ('entry', 'exit', 'adjustment')", name="valid_movement_type"
        ),
        UniqueConstraint("reversal_of_id", name="uq_inventory_movements_reversal"),
        Index("ix_inventory_movements_company_product", "company_id", "product_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    branch_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    product_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    movement_type: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity_delta: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    reason: Mapped[str] = mapped_column(String(240), nullable=False)
    source_type: Mapped[str | None] = mapped_column(String(24))
    source_id: Mapped[UUID | None] = mapped_column(Uuid)
    reversal_of_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("inventory_movements.id", ondelete="RESTRICT")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
