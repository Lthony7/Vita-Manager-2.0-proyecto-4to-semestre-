from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.core.schemas import InputModel
from app.db.models import (
    CashMovement,
    CommercialReturn,
    CommercialReturnLine,
    DocumentRefund,
    Product,
    Purchase,
    PurchaseLine,
    PurchasePayment,
    SaleInvoice,
    SaleLine,
    SalePayment,
)
from app.db.session import get_db
from app.modules.catalog.inventory import apply_movement
from app.modules.catalog.quantities import Quantity
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)
from app.modules.transactions.balances import DocumentKind, document_balance
from app.modules.transactions.cash_history import ReasonWrite
from app.modules.transactions.cash_service import current_locked, require_cash
from app.modules.transactions.idempotency import reserve_request, validate_replay
from app.modules.transactions.schemas import SalePaymentCreate

router = APIRouter(tags=["Devoluciones y reembolsos"])


class ReturnLineWrite(InputModel):
    line_id: UUID
    quantity: Quantity = Field(gt=0, le=1_000_000, decimal_places=3)


class ReturnWrite(ReasonWrite):
    is_cancellation: bool = False
    lines: list[ReturnLineWrite] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_lines(self) -> "ReturnWrite":
        if self.is_cancellation and self.lines:
            raise ValueError("La anulación compensa todas las líneas restantes automáticamente")
        if not self.is_cancellation and not self.lines:
            raise ValueError("Selecciona al menos una línea a devolver")
        if len({line.line_id for line in self.lines}) != len(self.lines):
            raise ValueError("No repitas líneas en una devolución")
        return self


def find_document(
    db: Session,
    context: TenantContext,
    kind: DocumentKind,
    document_id: UUID,
    *,
    lock: bool = False,
) -> Any:
    require_permission(f"{kind}:manage")(context)
    model: Any = SaleInvoice if kind == "sales" else Purchase
    query = select(model).where(
        model.id == document_id,
        model.company_id == context.company_id,
        model.branch_id.in_(context.branch_ids),
    )
    document = db.scalar(query.with_for_update() if lock else query)
    if document is None:
        raise HTTPException(
            404, detail={"code": "document_not_found", "message": "No se encontró el documento."}
        )
    return document


def return_response(db: Session, record: CommercialReturn) -> dict[str, object]:
    lines = db.scalars(
        select(CommercialReturnLine)
        .where(
            CommercialReturnLine.return_id == record.id,
            CommercialReturnLine.company_id == record.company_id,
        )
        .order_by(CommercialReturnLine.id)
    ).all()
    return {
        "id": str(record.id),
        "amount": str(record.amount),
        "is_cancellation": record.is_cancellation,
        "reason": record.reason,
        "created_at": record.created_at,
        "lines": [
            {
                "line_id": str(line.sale_line_id or line.purchase_line_id),
                "product_id": str(line.product_id),
                "quantity": float(line.quantity),
                "amount": str(line.amount),
                "unit_cost": str(line.unit_cost) if line.unit_cost is not None else None,
            }
            for line in lines
        ],
    }


@router.get("/{kind}/{document_id}/returns")
def list_returns(
    kind: DocumentKind,
    document_id: UUID,
    page: int = Query(1, ge=1),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    find_document(db, context, kind, document_id)
    relation = CommercialReturn.sale_id if kind == "sales" else CommercialReturn.purchase_id
    records = db.scalars(
        select(CommercialReturn)
        .where(CommercialReturn.company_id == context.company_id, relation == document_id)
        .order_by(CommercialReturn.created_at.desc(), CommercialReturn.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return [return_response(db, item) for item in records]


@router.post("/{kind}/{document_id}/returns", status_code=201)
def create_return(
    kind: DocumentKind,
    document_id: UUID,
    payload: ReturnWrite,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission(f"{kind}:manage")(context)
    reservation, replay = reserve_request(
        db, context, f"{kind}_return", idempotency_key, payload, document_id
    )
    document = find_document(db, context, kind, document_id, lock=True)
    if replay:
        record = db.get(CommercialReturn, reservation.result_id)
        if record is None or record.company_id != context.company_id:
            raise HTTPException(
                404, detail={"code": "return_not_found", "message": "No se encontró la devolución."}
            )
        validate_replay(db, context, record.branch_id, replay)
        return return_response(db, record)
    if document.status == "void":
        raise HTTPException(
            409, detail={"code": "document_void", "message": "El documento ya está anulado."}
        )
    line_model: Any = SaleLine if kind == "sales" else PurchaseLine
    line_relation = SaleLine.invoice_id if kind == "sales" else PurchaseLine.purchase_id
    returned_relation = (
        CommercialReturnLine.sale_line_id
        if kind == "sales"
        else CommercialReturnLine.purchase_line_id
    )
    lines = db.scalars(
        select(line_model).where(
            line_model.company_id == context.company_id, line_relation == document.id
        )
    ).all()
    by_id = {line.id: line for line in lines}
    prior: dict[UUID, tuple[Decimal, Decimal]] = {}
    for line in lines:
        qty, amount = db.execute(
            select(
                func.coalesce(func.sum(CommercialReturnLine.quantity), 0),
                func.coalesce(func.sum(CommercialReturnLine.amount), 0),
            ).where(
                CommercialReturnLine.company_id == context.company_id, returned_relation == line.id
            )
        ).one()
        prior[line.id] = (Decimal(qty), Decimal(amount))
    requested = (
        {
            line.id: line.quantity - prior[line.id][0]
            for line in lines
            if line.quantity > prior[line.id][0]
        }
        if payload.is_cancellation
        else {line.line_id: line.quantity for line in payload.lines}
    )
    if any(key not in by_id for key in requested):
        raise HTTPException(
            422,
            detail={
                "code": "invalid_return_line",
                "message": "Una línea no pertenece al documento.",
            },
        )
    products = db.scalars(
        select(Product)
        .where(
            Product.company_id == context.company_id,
            Product.id.in_({by_id[key].product_id for key in requested}),
        )
        .order_by(Product.id)
        .with_for_update()
    ).all()
    products_by_id = {product.id: product for product in products}
    record = CommercialReturn(
        company_id=context.company_id,
        branch_id=document.branch_id,
        user_id=context.user_id,
        sale_id=document.id if kind == "sales" else None,
        purchase_id=document.id if kind == "purchases" else None,
        reason=payload.reason,
        is_cancellation=payload.is_cancellation,
        amount=Decimal("0.00"),
    )
    db.add(record)
    db.flush()
    total = Decimal("0.00")
    for line_id, quantity in requested.items():
        line = by_id[line_id]
        prior_qty, prior_amount = prior[line_id]
        remaining = line.quantity - prior_qty
        if quantity > remaining or quantity <= 0:
            raise HTTPException(
                409,
                detail={
                    "code": "return_exceeds_quantity",
                    "message": "La cantidad supera el saldo disponible para devolver.",
                },
            )
        product = products_by_id.get(line.product_id)
        if product is None:
            raise HTTPException(
                409,
                detail={
                    "code": "missing_product",
                    "message": "El producto histórico no está disponible.",
                },
            )
        amount = (
            line.line_total - prior_amount
            if quantity == remaining
            else ((prior_qty + quantity) * line.line_total / line.quantity).quantize(
                Decimal("0.01")
            )
            - prior_amount
        )
        movement = apply_movement(
            db,
            context,
            product,
            document.branch_id,
            quantity if kind == "sales" else -quantity,
            f"Devolución de {document.code}",
            movement_type="entry" if kind == "sales" else "exit",
            entry_cost=line.unit_cost if kind == "sales" else None,
            source_type="sale_return" if kind == "sales" else "purchase_return",
            source_id=record.id,
        )
        db.add(
            CommercialReturnLine(
                company_id=context.company_id,
                return_id=record.id,
                product_id=product.id,
                sale_line_id=line.id if kind == "sales" else None,
                purchase_line_id=line.id if kind == "purchases" else None,
                quantity=quantity,
                unit_cost=movement.unit_cost,
                amount=amount,
            )
        )
        total += amount
    record.amount = total
    reservation.result_id = record.id
    db.flush()
    balances = document_balance(db, kind, context.company_id, document.id, document.total)
    document.status = (
        "void" if payload.is_cancellation else "pending" if balances["balance_due"] > 0 else "paid"
    )
    record_event(
        db,
        context,
        kind,
        document.id,
        "cancelled" if payload.is_cancellation else "returned",
        {"return_id": str(record.id), "amount": str(total), "reason": payload.reason},
        branch_id=document.branch_id,
    )
    db.commit()
    return return_response(db, record)


@router.post("/{kind}/{document_id}/refunds", status_code=201)
def create_refund(
    kind: DocumentKind,
    document_id: UUID,
    payload: SalePaymentCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission(f"{kind}:manage")(context)
    reservation, replay = reserve_request(
        db, context, f"{kind}_refund", idempotency_key, payload, document_id
    )
    document = find_document(db, context, kind, document_id, lock=True)
    if replay:
        existing = db.get(DocumentRefund, reservation.result_id)
        if existing is None or existing.company_id != context.company_id:
            raise HTTPException(
                404, detail={"code": "refund_not_found", "message": "No se encontró el reembolso."}
            )
        validate_replay(db, context, existing.branch_id, replay)
        return {"id": str(existing.id), "amount": str(existing.amount), "method": existing.method}
    balances = document_balance(db, kind, context.company_id, document.id, document.total)
    if payload.amount > balances["credit_balance"]:
        raise HTTPException(
            409,
            detail={
                "code": "refund_exceeds_credit",
                "message": "El reembolso supera el saldo a favor pendiente.",
            },
        )
    session = current_locked(db, context, document.branch_id)
    if kind == "sales" and payload.method == "cash":
        require_cash(db, session, payload.amount)
    refund_id = uuid4()
    movement = CashMovement(
        company_id=context.company_id,
        branch_id=document.branch_id,
        session_id=session.id,
        user_id=context.user_id,
        movement_type="expense" if kind == "sales" else "income",
        amount=payload.amount,
        method=payload.method,
        affects_cash=payload.method == "cash",
        description=f"Reembolso {document.code}",
        source_type="document_refund",
        source_id=refund_id,
    )
    db.add(movement)
    db.flush()
    refund = DocumentRefund(
        id=refund_id,
        company_id=context.company_id,
        branch_id=document.branch_id,
        user_id=context.user_id,
        sale_id=document.id if kind == "sales" else None,
        purchase_id=document.id if kind == "purchases" else None,
        cash_movement_id=movement.id,
        amount=payload.amount,
        method=payload.method,
    )
    db.add(refund)
    reservation.result_id = refund.id
    record_event(
        db,
        context,
        kind,
        document.id,
        "refunded",
        {"amount": str(payload.amount), "refund_id": str(refund.id)},
        branch_id=document.branch_id,
    )
    db.commit()
    return {"id": str(refund.id), "amount": str(refund.amount), "method": refund.method}


@router.get("/{kind}/{document_id}/settlements")
def settlements(
    kind: DocumentKind,
    document_id: UUID,
    page: int = Query(1, ge=1),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    find_document(db, context, kind, document_id)
    model: Any = SalePayment if kind == "sales" else PurchasePayment
    relation = SalePayment.invoice_id if kind == "sales" else PurchasePayment.purchase_id
    refunds_relation = DocumentRefund.sale_id if kind == "sales" else DocumentRefund.purchase_id
    payments = db.scalars(
        select(model)
        .where(model.company_id == context.company_id, relation == document_id)
        .order_by(model.created_at.desc(), model.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    refunds = db.scalars(
        select(DocumentRefund)
        .where(DocumentRefund.company_id == context.company_id, refunds_relation == document_id)
        .order_by(DocumentRefund.created_at.desc(), DocumentRefund.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()

    def serialize(item: Any) -> dict[str, object]:
        return {
            "id": str(item.id),
            "amount": str(item.amount),
            "method": item.method,
            "created_at": item.created_at,
        }

    return {
        "payments": [serialize(item) for item in payments],
        "refunds": [serialize(item) for item in refunds],
    }
