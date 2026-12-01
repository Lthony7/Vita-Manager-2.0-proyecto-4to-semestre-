from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import Field, field_validator
from sqlalchemy import select, true
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.core.dates import utc_date_range
from app.core.schemas import InputModel
from app.db.models import CashMovement, CashSession, Expense
from app.db.session import get_db
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)
from app.modules.transactions.cash_service import reverse_movement
from app.modules.transactions.idempotency import reserve_request, validate_replay
from app.modules.transactions.router import cash_session_response
from app.modules.transactions.schemas import CashMovementRead, CashSessionRead

router = APIRouter(tags=["Trazabilidad financiera"])


class ReasonWrite(InputModel):
    reason: str = Field(min_length=5, max_length=240)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        if len(value.strip()) < 5:
            raise ValueError("Describe el motivo de la corrección")
        return value.strip()


@router.get("/cash-sessions/history", response_model=list[CashSessionRead])
def cash_history(
    branch_id: UUID | None = None,
    page: int = Query(1, ge=1),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    require_permission("cash:manage")(context)
    if branch_id is not None and branch_id not in context.branch_ids:
        raise HTTPException(
            403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    date_from, date_to = utc_date_range(date_from, date_to)
    sessions = db.scalars(
        select(CashSession)
        .where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id.in_(context.branch_ids),
            CashSession.branch_id == branch_id if branch_id else true(),
            CashSession.opened_at >= date_from if date_from else true(),
            CashSession.opened_at <= date_to if date_to else true(),
        )
        .order_by(CashSession.opened_at.desc(), CashSession.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return [cash_session_response(db, item) for item in sessions]


@router.post(
    "/cash-movements/{movement_id}/reverse", response_model=CashMovementRead, status_code=201
)
def reverse_manual(
    movement_id: UUID,
    payload: ReasonWrite,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> CashMovement:
    require_permission("cash:manage")(context)
    reservation, replay = reserve_request(
        db, context, "cash_reversal", idempotency_key, payload, movement_id
    )
    if replay:
        existing = db.get(CashMovement, reservation.result_id)
        if existing is None or existing.company_id != context.company_id:
            raise HTTPException(
                404,
                detail={"code": "movement_not_found", "message": "No se encontró el movimiento."},
            )
        validate_replay(db, context, existing.branch_id, replay)
        return existing
    original = db.scalar(
        select(CashMovement)
        .where(
            CashMovement.id == movement_id,
            CashMovement.company_id == context.company_id,
            CashMovement.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if original is None:
        raise HTTPException(
            404, detail={"code": "movement_not_found", "message": "No se encontró el movimiento."}
        )
    if original.source_type is not None:
        raise HTTPException(
            409,
            detail={
                "code": "document_correction_required",
                "message": "Corrige el documento de origen para conservar sus saldos.",
            },
        )
    movement = reverse_movement(db, context, original, payload.reason)
    reservation.result_id = movement.id
    db.commit()
    return movement


@router.post("/expenses/{expense_id}/void", response_model=CashMovementRead, status_code=201)
def void_expense(
    expense_id: UUID,
    payload: ReasonWrite,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> CashMovement:
    require_permission("expenses:manage")(context)
    reservation, replay = reserve_request(
        db, context, "expense_void", idempotency_key, payload, expense_id
    )
    if replay:
        existing = db.get(CashMovement, reservation.result_id)
        if existing is None or existing.company_id != context.company_id:
            raise HTTPException(
                404, detail={"code": "expense_not_found", "message": "No se encontró el gasto."}
            )
        validate_replay(db, context, existing.branch_id, replay)
        return existing
    expense = db.scalar(
        select(Expense)
        .where(
            Expense.id == expense_id,
            Expense.company_id == context.company_id,
            Expense.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if expense is None:
        raise HTTPException(
            404, detail={"code": "expense_not_found", "message": "No se encontró el gasto."}
        )
    if expense.status == "void":
        raise HTTPException(
            409, detail={"code": "expense_already_void", "message": "El gasto ya fue anulado."}
        )
    original = db.scalar(
        select(CashMovement)
        .where(
            CashMovement.id == expense.cash_movement_id,
            CashMovement.company_id == context.company_id,
        )
        .with_for_update()
    )
    if original is None:
        raise HTTPException(
            409,
            detail={
                "code": "missing_movement",
                "message": "El gasto no tiene un movimiento asociado válido.",
            },
        )
    movement = reverse_movement(db, context, original, payload.reason)
    expense.status = "void"
    reservation.result_id = movement.id
    record_event(
        db,
        context,
        "expenses",
        expense.id,
        "voided",
        {"reason": payload.reason, "compensation_id": str(movement.id)},
        branch_id=expense.branch_id,
    )
    db.commit()
    return movement
