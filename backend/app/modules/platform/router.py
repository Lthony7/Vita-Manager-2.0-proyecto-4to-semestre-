from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.db.models import (
    Branch,
    Company,
    Membership,
    PlanVersion,
    PlatformAccess,
    PlatformAuditEvent,
    Subscription,
    User,
)
from app.db.session import get_db
from app.modules.identity.schemas import TokenResponse
from app.modules.platform.context import PlatformContext, ensure_administrator, get_platform_context
from app.modules.platform.schemas import AccessGrant, AccessUpdate, PlatformLogin
from app.modules.platform.service import login_platform, logout_platform, set_access
from app.modules.subscriptions.service import effective_status, money

router = APIRouter(prefix="/platform", tags=["Administración global"])


@router.post("/auth/token", response_model=TokenResponse)
def token(
    payload: PlatformLogin,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    return login_platform(db, payload, settings)


@router.get("/auth/me")
def profile(
    context: PlatformContext = Depends(get_platform_context), db: Session = Depends(get_db)
) -> dict[str, object]:
    user = db.get(User, context.user_id)
    assert user is not None
    return {
        "user_id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": context.role,
    }


@router.post("/auth/logout", status_code=204)
def logout(
    context: PlatformContext = Depends(get_platform_context), db: Session = Depends(get_db)
) -> None:
    logout_platform(db, context)


@router.get("/overview")
def overview(
    context: PlatformContext = Depends(get_platform_context), db: Session = Depends(get_db)
) -> dict[str, object]:
    def count(
        model: type[Company] | type[Branch] | type[PlatformAccess], *conditions: object
    ) -> int:
        statement = select(func.count()).select_from(model)
        for condition in conditions:
            statement = statement.where(condition)  # type: ignore[arg-type]
        return db.scalar(statement) or 0

    today = date.today()
    active_states = ("active", "trial", "past_due")
    active_filter = (
        Subscription.status.in_(active_states),
        Subscription.ends_on >= today,
    )
    active_subscriptions = (
        db.scalar(select(func.count()).select_from(Subscription).where(*active_filter)) or 0
    )
    expiring = (
        db.scalar(
            select(func.count())
            .select_from(Subscription)
            .where(*active_filter, Subscription.ends_on <= today + timedelta(days=30))
        )
        or 0
    )
    without_subscription = (
        db.scalar(
            select(func.count())
            .select_from(Company)
            .outerjoin(Subscription, Subscription.company_id == Company.id)
            .where(Subscription.id.is_(None))
        )
        or 0
    )
    revenue = db.scalar(
        select(func.coalesce(func.sum(PlanVersion.price_monthly), 0))
        .select_from(Subscription)
        .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
        .where(*active_filter)
    )
    return {
        "companies": count(Company),
        "active_companies": count(Company, Company.status == "active"),
        "active_branches": count(Branch, Branch.status == "active"),
        "active_platform_accounts": db.scalar(
            select(func.count())
            .select_from(PlatformAccess)
            .join(User)
            .where(PlatformAccess.is_active.is_(True), User.is_active.is_(True))
        )
        or 0,
        "active_subscriptions": active_subscriptions,
        "expiring_30_days": expiring,
        "companies_without_subscription": without_subscription,
        "monthly_recurring_revenue": money(Decimal(str(revenue or 0))),
    }


@router.get("/companies")
def companies(
    search: str = Query("", max_length=180),
    state: Literal["all", "active", "suspended"] = "all",
    page: int = Query(1, ge=1),
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    query = select(Company)
    if search.strip():
        query = query.where(
            or_(
                Company.legal_name.icontains(search.strip(), autoescape=True),
                Company.trade_name.icontains(search.strip(), autoescape=True),
            )
        )
    if state != "all":
        query = query.where(Company.status == state)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    branch_count = (
        select(func.count())
        .select_from(Branch)
        .where(Branch.company_id == Company.id)
        .correlate(Company)
        .scalar_subquery()
    )
    member_count = (
        select(func.count())
        .select_from(Membership)
        .where(Membership.company_id == Company.id, Membership.status == "active")
        .correlate(Company)
        .scalar_subquery()
    )
    rows = db.execute(
        query.add_columns(branch_count, member_count)
        .order_by(Company.legal_name, Company.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    subscriptions = {
        item.company_id: item
        for item in db.scalars(
            select(Subscription)
            .where(Subscription.company_id.in_([company.id for company, _, _ in rows]))
            .options(joinedload(Subscription.plan_version).joinedload(PlanVersion.plan))
        )
    }
    today = date.today()
    return {
        "items": [
            {
                "id": company.id,
                "legal_name": company.legal_name,
                "trade_name": company.trade_name,
                "status": company.status,
                "branches": branches,
                "active_memberships": members,
                "subscription_status": effective_status(subscriptions.get(company.id), today),
                "plan_name": (
                    subscriptions[company.id].plan_version.plan.name
                    if company.id in subscriptions
                    else None
                ),
                "ends_on": (
                    subscriptions[company.id].ends_on if company.id in subscriptions else None
                ),
            }
            for company, branches, members in rows
        ],
        "total": total,
        "page": page,
        "page_size": 20,
    }


@router.get("/administrators")
def administrators(
    page: int = Query(1, ge=1),
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(PlatformAccess, User)
        .join(User)
        .order_by(PlatformAccess.created_at, PlatformAccess.user_id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return {
        "items": [
            {
                "user_id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "role": access.role,
                "is_active": access.is_active,
                "user_active": user.is_active,
            }
            for access, user in rows
        ],
        "total": db.scalar(select(func.count()).select_from(PlatformAccess)) or 0,
        "page": page,
        "page_size": 20,
    }


@router.post("/administrators", status_code=201)
def grant(
    payload: AccessGrant,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    ensure_administrator(context)
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    if user is None:
        raise HTTPException(
            404,
            detail={
                "code": "user_not_found",
                "message": "Primero aprovisiona la cuenta del usuario en el servidor.",
            },
        )
    access = set_access(db, user.id, AccessUpdate(**payload.model_dump(exclude={"email"})), context)
    db.commit()
    return {"user_id": access.user_id, "role": access.role, "is_active": access.is_active}


@router.put("/administrators/{user_id}")
def update_access(
    user_id: UUID,
    payload: AccessUpdate,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    ensure_administrator(context)
    if db.get(PlatformAccess, user_id) is None:
        raise HTTPException(
            404,
            detail={
                "code": "platform_access_not_found",
                "message": "No se encontró el acceso global.",
            },
        )
    access = set_access(db, user_id, payload, context)
    db.commit()
    return {"user_id": access.user_id, "role": access.role, "is_active": access.is_active}


@router.get("/audit")
def audit(
    page: int = Query(1, ge=1),
    action: Literal[
        "all",
        "access_granted",
        "access_updated",
        "login_succeeded",
        "sessions_revoked",
        "plan_created",
        "plan_updated",
        "plan_version_created",
        "subscription_assigned",
        "subscription_renewed",
        "subscription_canceled",
        "company_created",
        "company_updated",
        "branch_saved",
        "membership_saved",
    ] = "all",
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    query = select(PlatformAuditEvent)
    if action != "all":
        query = query.where(PlatformAuditEvent.action == action)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.add_columns(User.full_name.label("actor_name"))
        .outerjoin(User, User.id == PlatformAuditEvent.actor_user_id)
        .order_by(PlatformAuditEvent.created_at.desc(), PlatformAuditEvent.id)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return {
        "items": [
            {
                "id": event.id,
                "actor_user_id": event.actor_user_id,
                "actor_name": actor_name,
                "source": event.source,
                "action": event.action,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "reason": event.reason,
                "details": event.details,
                "created_at": event.created_at,
            }
            for event, actor_name in rows
        ],
        "total": total,
        "page": page,
        "page_size": 20,
    }
