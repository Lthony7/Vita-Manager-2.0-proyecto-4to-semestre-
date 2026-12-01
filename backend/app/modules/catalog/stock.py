from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.core.schemas import InputModel
from app.db.models import Branch, InventoryPosition, Product
from app.db.session import get_db
from app.modules.catalog.inventory import position_for_update, stock_quantity, validate_quantity
from app.modules.catalog.quantities import Quantity
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)

router = APIRouter(tags=["Inventario por sucursal"])


class MinimumStockWrite(InputModel):
    minimum_stock: Quantity | None = Field(default=None, ge=0, le=2_147_483_647, decimal_places=3)


def find_product(
    db: Session, context: TenantContext, product_id: UUID, *, lock: bool = False
) -> Product:
    query = select(Product).where(
        Product.id == product_id, Product.company_id == context.company_id
    )
    product = db.scalar(query.with_for_update() if lock else query)
    if product is None:
        raise HTTPException(
            404, detail={"code": "product_not_found", "message": "No se encontró el producto."}
        )
    return product


@router.get("/products/{product_id}/stock")
def branch_stock(
    product_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    require_permission("inventory:manage")(context)
    product = find_product(db, context, product_id)
    branches = db.scalars(
        select(Branch)
        .where(Branch.company_id == context.company_id, Branch.id.in_(context.branch_ids))
        .order_by(Branch.name, Branch.id)
    ).all()
    items = []
    for branch in branches:
        quantity = stock_quantity(db, context.company_id, branch.id, product.id)
        position = db.get(InventoryPosition, (context.company_id, branch.id, product.id))
        minimum = (
            position.minimum_stock
            if position and position.minimum_stock is not None
            else product.minimum_stock
        )
        cost = position.average_cost if position else None
        value = quantity * cost if cost is not None else (Decimal("0") if quantity == 0 else None)
        items.append(
            {
                "branch_id": str(branch.id),
                "branch_name": branch.name,
                "quantity": float(quantity),
                "minimum_stock": float(minimum),
                "minimum_override": float(position.minimum_stock)
                if position and position.minimum_stock is not None
                else None,
                "average_cost": str(cost) if cost is not None else None,
                "inventory_value": str(value.quantize(Decimal("0.01")))
                if value is not None
                else None,
                "low_stock": minimum > 0 and quantity <= minimum,
            }
        )
    return items


@router.patch("/products/{product_id}/stock/{branch_id}")
def update_minimum(
    product_id: UUID,
    branch_id: UUID,
    payload: MinimumStockWrite,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("inventory:manage")(context)
    if branch_id not in context.branch_ids:
        raise HTTPException(
            403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    product = find_product(db, context, product_id, lock=True)
    if payload.minimum_stock is not None:
        validate_quantity(product, payload.minimum_stock)
    position = position_for_update(db, context, branch_id, product)
    if position.minimum_stock != payload.minimum_stock:
        record_event(
            db,
            context,
            "products",
            product.id,
            "minimum_stock_changed",
            {
                "before": str(position.minimum_stock)
                if position.minimum_stock is not None
                else None,
                "after": str(payload.minimum_stock) if payload.minimum_stock is not None else None,
            },
            branch_id=branch_id,
        )
        position.minimum_stock = payload.minimum_stock
    db.commit()
    return {
        "minimum_stock": float(payload.minimum_stock) if payload.minimum_stock is not None else None
    }
