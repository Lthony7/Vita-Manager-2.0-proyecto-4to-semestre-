from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.db.models.catalog import InventoryMovement, Product
from app.db.models.inventory import InventoryPosition
from app.modules.identity.context import TenantContext


def validate_quantity(product: Product, quantity: Decimal) -> None:
    if not product.allow_fractional and quantity != quantity.to_integral_value():
        raise HTTPException(
            422,
            detail={
                "code": "integer_quantity_required",
                "message": f"{product.name} requiere cantidades enteras.",
            },
        )


def stock_quantity(db: Session, company_id: UUID, branch_id: UUID, product_id: UUID) -> Decimal:
    return Decimal(
        db.scalar(
            select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0)).where(
                InventoryMovement.company_id == company_id,
                InventoryMovement.branch_id == branch_id,
                InventoryMovement.product_id == product_id,
            )
        )
        or 0
    )


def position_for_update(
    db: Session, context: TenantContext, branch_id: UUID, product: Product
) -> InventoryPosition:
    # Caller must hold the product row lock. This also serializes the first position creation.
    position = db.get(InventoryPosition, (context.company_id, branch_id, product.id))
    if position is None:
        position = InventoryPosition(
            company_id=context.company_id, branch_id=branch_id, product_id=product.id
        )
        db.add(position)
        db.flush()
    return position


def apply_movement(
    db: Session,
    context: TenantContext,
    product: Product,
    branch_id: UUID,
    quantity: Decimal,
    reason: str,
    *,
    movement_type: str,
    entry_cost: Decimal | None = None,
    source_type: str | None = None,
    source_id: UUID | None = None,
) -> InventoryMovement:
    """Append ledger and update weighted average in the caller's transaction and product lock."""
    validate_quantity(product, quantity)
    db.flush()
    current = stock_quantity(db, context.company_id, branch_id, product.id)
    remaining = current + quantity
    if remaining < 0:
        raise HTTPException(
            409,
            detail={
                "code": "insufficient_stock",
                "message": "El movimiento dejaría existencias negativas.",
            },
        )
    position = position_for_update(db, context, branch_id, product)
    cost = position.average_cost
    if quantity > 0:
        cost = entry_cost
        if current == 0:
            position.average_cost = entry_cost
        elif entry_cost is None or position.average_cost is None:
            position.average_cost = None
        else:
            position.average_cost = (
                (current * position.average_cost + quantity * entry_cost) / remaining
            ).quantize(Decimal("0.000001"))
    elif remaining == 0:
        position.average_cost = None
    movement = InventoryMovement(
        company_id=context.company_id,
        branch_id=branch_id,
        product_id=product.id,
        user_id=context.user_id,
        movement_type=movement_type,
        quantity_delta=quantity,
        unit_cost=cost,
        reason=reason,
        source_type=source_type,
        source_id=source_id,
    )
    db.add(movement)
    db.flush()
    record_event(
        db,
        context,
        "inventory_movements",
        movement.id,
        "created",
        {
            "quantity": str(quantity),
            "unit_cost": str(cost) if cost is not None else None,
            "source_type": source_type,
            "source_id": str(source_id) if source_id else None,
        },
        branch_id=branch_id,
    )
    return movement
