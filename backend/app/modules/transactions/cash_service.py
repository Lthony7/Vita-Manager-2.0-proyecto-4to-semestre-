from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.db.models import CashMovement, CashSession
from app.modules.identity.context import TenantContext


def cash_available(db: Session, session: CashSession) -> Decimal:
    db.flush()
    change = db.scalar(
        select(
            func.coalesce(
                func.sum(
                    case(
                        (CashMovement.movement_type == "income", CashMovement.amount),
                        else_=-CashMovement.amount,
                    )
                ),
                0,
            )
        ).where(
            CashMovement.company_id == session.company_id,
            CashMovement.session_id == session.id,
            CashMovement.affects_cash.is_(True),
        )
    ) or Decimal("0")
    return session.opening_cash + change


def require_cash(db: Session, session: CashSession, amount: Decimal) -> None:
    if cash_available(db, session) < amount:
        raise HTTPException(
            409,
            detail={
                "code": "insufficient_cash",
                "message": "La caja no tiene suficiente efectivo para este egreso.",
            },
        )


def current_locked(db: Session, context: TenantContext, branch_id: UUID) -> CashSession:
    if branch_id not in context.branch_ids:
        raise HTTPException(
            403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    session = db.scalar(
        select(CashSession)
        .where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == branch_id,
            CashSession.status == "open",
        )
        .with_for_update()
    )
    if session is None:
        raise HTTPException(
            409,
            detail={
                "code": "cash_session_required",
                "message": "Abre una caja en esta sucursal para registrar la compensación.",
            },
        )
    return session


def reverse_movement(
    db: Session, context: TenantContext, original: CashMovement, reason: str
) -> CashMovement:
    # Caller locks original first; close/open paths never lock a movement, avoiding a lock cycle.
    if original.reversal_of_id is not None or db.scalar(
        select(CashMovement.id).where(
            CashMovement.company_id == context.company_id,
            CashMovement.reversal_of_id == original.id,
        )
    ):
        raise HTTPException(
            409,
            detail={
                "code": "already_reversed",
                "message": "Este movimiento ya fue compensado o es una compensación.",
            },
        )
    session = current_locked(db, context, original.branch_id)
    direction = "expense" if original.movement_type == "income" else "income"
    if direction == "expense" and original.affects_cash:
        require_cash(db, session, original.amount)
    movement = CashMovement(
        company_id=context.company_id,
        branch_id=original.branch_id,
        session_id=session.id,
        user_id=context.user_id,
        movement_type=direction,
        amount=original.amount,
        method=original.method,
        affects_cash=original.affects_cash,
        description=f"Compensación: {reason}"[:240],
        source_type="cash_reversal",
        source_id=original.id,
        reversal_of_id=original.id,
    )
    db.add(movement)
    db.flush()
    record_event(
        db,
        context,
        "cash_movements",
        movement.id,
        "reversed",
        {"original_id": str(original.id), "reason": reason},
        branch_id=original.branch_id,
    )
    return movement
