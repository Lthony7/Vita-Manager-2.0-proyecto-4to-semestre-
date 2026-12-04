from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.core.schemas import InputModel
from app.db.models import (
    AuditEvent,
    Client,
    Product,
    ProductCategory,
    Purchase,
    PurchasePayment,
    SaleInvoice,
    SalePayment,
    Supplier,
)
from app.db.session import get_db
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)
from app.modules.transactions.balances import document_balance

router = APIRouter(tags=["Relaciones comerciales"])
Kind = Literal["clients", "suppliers", "products", "categories"]


class StateChange(InputModel):
    is_active: bool


def partner(
    db: Session, context: TenantContext, kind: Kind, entity_id: UUID, *, write: bool = False
) -> Any:
    require_permission(
        ("clients:manage" if write else "clients:read")
        if kind == "clients"
        else ("catalog:manage" if write else "catalog:read")
    )(context)
    model: Any = {
        "clients": Client,
        "suppliers": Supplier,
        "products": Product,
        "categories": ProductCategory,
    }[kind]
    query = select(model).where(model.company_id == context.company_id, model.id == entity_id)
    item = db.scalar(query.with_for_update() if write else query)
    if item is None:
        raise HTTPException(
            404, detail={"code": "partner_not_found", "message": "No se encontró el registro."}
        )
    return item


@router.patch("/{kind}/{entity_id}/state")
def change_state(
    kind: Kind,
    entity_id: UUID,
    payload: StateChange,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    item = partner(db, context, kind, entity_id, write=True)
    if item.is_active != payload.is_active:
        record_event(
            db,
            context,
            kind,
            item.id,
            "state_changed",
            {"before": item.is_active, "after": payload.is_active},
        )
        item.is_active = payload.is_active
        db.commit()
    return {"id": item.id, "is_active": item.is_active}


@router.get("/{kind}/{entity_id}/audit")
def audit_history(
    kind: Kind,
    entity_id: UUID,
    page: int = Query(1, ge=1),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    partner(db, context, kind, entity_id)
    conditions = [
        AuditEvent.company_id == context.company_id,
        AuditEvent.entity_type == kind,
        AuditEvent.entity_id == entity_id,
        or_(AuditEvent.branch_id.is_(None), AuditEvent.branch_id.in_(context.branch_ids)),
    ]
    rows = db.scalars(
        select(AuditEvent)
        .where(*conditions)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "user_id": row.user_id,
                "action": row.action,
                "details": row.details,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        "total": db.scalar(select(func.count()).select_from(AuditEvent).where(*conditions)),
        "page": page,
    }


@router.get("/{kind}/{entity_id}/history")
def commercial_history(
    kind: Kind,
    entity_id: UUID,
    page: int = Query(1, ge=1),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if kind not in {"clients", "suppliers"}:
        raise HTTPException(
            404,
            detail={
                "code": "history_unavailable",
                "message": "Consulta el historial de movimientos del producto.",
            },
        )
    partner(db, context, kind, entity_id)
    require_permission("sales:manage" if kind == "clients" else "purchases:manage")(context)
    model: Any = SaleInvoice if kind == "clients" else Purchase
    payment: Any = SalePayment if kind == "clients" else PurchasePayment
    relation = model.client_id if kind == "clients" else model.supplier_id
    payment_relation = payment.invoice_id if kind == "clients" else payment.purchase_id
    paid = (
        select(func.coalesce(func.sum(payment.amount), 0))
        .where(payment.company_id == context.company_id, payment_relation == model.id)
        .correlate(model)
        .scalar_subquery()
    )
    conditions = [
        model.company_id == context.company_id,
        model.branch_id.in_(context.branch_ids),
        relation == entity_id,
    ]
    rows = db.execute(
        select(model, paid.label("paid"))
        .where(*conditions)
        .order_by(model.created_at.desc(), model.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    items = []
    for doc, _ in rows:
        balances = document_balance(
            db, "sales" if kind == "clients" else "purchases", context.company_id, doc.id, doc.total
        )
        items.append(
            {
                "id": doc.id,
                "code": doc.code,
                "branch_id": doc.branch_id,
                "total": str(doc.total),
                "status": doc.status,
                "created_at": doc.created_at,
                **{key: str(value) for key, value in balances.items()},
            }
        )
    return {
        "items": items,
        "total": db.scalar(select(func.count()).select_from(model).where(*conditions)),
        "page": page,
    }
