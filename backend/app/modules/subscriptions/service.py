"""Estado efectivo de suscripciones, funcionalidades y límites del comercio."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    Branch,
    Company,
    Membership,
    Plan,
    PlanVersion,
    Product,
    Subscription,
    SubscriptionPeriod,
)

FEATURE_CODES = (
    "clients",
    "catalog",
    "inventory",
    "sales",
    "purchases",
    "cash",
    "expenses",
    "reports",
)
FEATURE_LABELS = {
    "clients": "Clientes y proveedores",
    "catalog": "Catálogo de productos",
    "inventory": "Inventario y kardex",
    "sales": "Ventas, facturas y devoluciones",
    "purchases": "Compras y cuentas por pagar",
    "cash": "Caja y movimientos",
    "expenses": "Gastos",
    "reports": "Reportes comerciales",
}
ALL_FEATURES = frozenset(FEATURE_CODES)
RESOURCE_LABELS = {
    "users": "usuarios activos",
    "branches": "sucursales activas",
    "products": "productos activos",
}


@dataclass(frozen=True)
class EffectiveSubscription:
    subscription: Subscription | None
    plan: Plan | None
    plan_version: PlanVersion | None
    status: str
    allowed: bool
    ends_on: date | None
    features: frozenset[str] | None
    limits: dict[str, int | None] | None


def month_days(year: int, month: int) -> int:
    if month == 2:
        return 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28
    if month in {4, 6, 9, 11}:
        return 30
    return 31


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(start.day, month_days(year, month)))


def period_end(start: date, months: int) -> date:
    return add_months(start, months) - timedelta(days=1)


def load_subscription(db: Session, company_id: UUID) -> Subscription | None:
    return db.scalar(
        select(Subscription)
        .where(Subscription.company_id == company_id)
        .options(joinedload(Subscription.plan_version).joinedload(PlanVersion.plan))
        .execution_options(populate_existing=True)
    )


def effective_status(subscription: Subscription | None, today: date) -> str:
    if subscription is None:
        return "unsubscribed"
    if subscription.status == "canceled":
        return "canceled"
    if subscription.status == "expired" or subscription.ends_on < today:
        return "expired"
    return subscription.status


def effective_subscription(
    db: Session, company_id: UUID, today: date | None = None
) -> EffectiveSubscription:
    subscription = load_subscription(db, company_id)
    if subscription is None:
        return EffectiveSubscription(
            subscription=None,
            plan=None,
            plan_version=None,
            status="unsubscribed",
            allowed=True,
            ends_on=None,
            features=None,
            limits=None,
        )
    version = subscription.plan_version
    plan = version.plan
    status = effective_status(subscription, today or date.today())
    allowed = status in {"active", "trial", "past_due"}
    return EffectiveSubscription(
        subscription=subscription,
        plan=plan,
        plan_version=version,
        status=status,
        allowed=allowed,
        ends_on=subscription.ends_on,
        features=frozenset(version.features),
        limits={
            "users": version.max_users,
            "branches": version.max_branches,
            "products": version.max_products,
        },
    )


def usage_for(db: Session, company_id: UUID) -> dict[str, int]:
    return {
        "users": db.scalar(
            select(func.count())
            .select_from(Membership)
            .where(Membership.company_id == company_id, Membership.status == "active")
        )
        or 0,
        "branches": db.scalar(
            select(func.count())
            .select_from(Branch)
            .where(Branch.company_id == company_id, Branch.status == "active")
        )
        or 0,
        "products": db.scalar(
            select(func.count())
            .select_from(Product)
            .where(Product.company_id == company_id, Product.is_active.is_(True))
        )
        or 0,
    }


def subscription_inactive() -> HTTPException:
    return HTTPException(
        403,
        detail={
            "code": "subscription_inactive",
            "message": "La suscripción del comercio no está activa. Contacta al administrador.",
        },
    )


def enforce_limit(db: Session, company_id: UUID, resource: str) -> None:
    effective = effective_subscription(db, company_id)
    if not effective.allowed:
        raise subscription_inactive()
    if effective.limits is None:
        return
    limit = effective.limits[resource]
    if limit is None:
        return
    used = usage_for(db, company_id)[resource]
    if used >= limit:
        raise HTTPException(
            409,
            detail={
                "code": "plan_limit_reached",
                "message": (
                    f"El plan alcanzó el límite de {limit} {RESOURCE_LABELS[resource]}. "
                    "Actualiza el plan para continuar."
                ),
            },
        )


def feature_for_permission(permission_code: str) -> str | None:
    prefix = permission_code.split(":", 1)[0]
    return prefix if prefix in ALL_FEATURES else None


def feature_allowed(effective: EffectiveSubscription, feature: str) -> bool:
    return effective.features is None or feature in effective.features


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def plan_payload(version: PlanVersion) -> dict[str, object]:
    return {
        "id": version.id,
        "version": version.version,
        "price_monthly": money(version.price_monthly),
        "billing_months": version.billing_months,
        "max_users": version.max_users,
        "max_branches": version.max_branches,
        "max_products": version.max_products,
        "features": sorted(version.features),
        "is_available": version.is_available,
        "created_at": version.created_at,
    }


def limits_payload(
    effective: EffectiveSubscription, usage: dict[str, int]
) -> list[dict[str, object]]:
    limits = effective.limits or {"users": None, "branches": None, "products": None}
    result: list[dict[str, object]] = []
    for key in ("users", "branches", "products"):
        limit = limits[key]
        used = usage[key]
        result.append(
            {
                "key": key,
                "label": RESOURCE_LABELS[key].capitalize(),
                "limit": limit,
                "used": used,
                "remaining": None if limit is None else max(limit - used, 0),
            }
        )
    return result


def periods_payload(db: Session, subscription_id: UUID) -> list[dict[str, object]]:
    periods = list(
        db.scalars(
            select(SubscriptionPeriod)
            .where(SubscriptionPeriod.subscription_id == subscription_id)
            .order_by(SubscriptionPeriod.starts_on.desc())
            .limit(12)
        )
    )
    return [
        {
            "id": period.id,
            "starts_on": period.starts_on,
            "ends_on": period.ends_on,
            "amount": money(period.amount),
            "currency": period.currency,
            "status": period.status,
        }
        for period in periods
    ]


def subscription_summary(db: Session, company_id: UUID) -> dict[str, object]:
    effective = effective_subscription(db, company_id)
    usage = usage_for(db, company_id)
    subscription = effective.subscription
    version = effective.plan_version
    plan = effective.plan
    company = db.get(Company, company_id)
    return {
        "company_id": company_id,
        "company_name": company.legal_name if company else None,
        "effective_status": effective.status,
        "allowed": effective.allowed,
        "plan": (
            {
                "id": plan.id,
                "code": plan.code,
                "name": plan.name,
                "description": plan.description,
                "status": plan.status,
                "version": plan_payload(version),
            }
            if plan and version
            else None
        ),
        "subscription": (
            {
                "id": subscription.id,
                "status": subscription.status,
                "starts_on": subscription.starts_on,
                "ends_on": subscription.ends_on,
                "auto_renew": subscription.auto_renew,
                "cancel_at_period_end": subscription.cancel_at_period_end,
                "canceled_at": subscription.canceled_at,
            }
            if subscription
            else None
        ),
        "limits": limits_payload(effective, usage),
        "usage": usage,
        "features": (
            [
                {"code": code, "name": FEATURE_LABELS[code], "enabled": code in effective.features}
                for code in FEATURE_CODES
            ]
            if effective.features is not None
            else [
                {"code": code, "name": FEATURE_LABELS[code], "enabled": True}
                for code in FEATURE_CODES
            ]
        ),
        "periods": periods_payload(db, subscription.id) if subscription else [],
    }


def new_period(
    subscription: Subscription, start: date, months: int, price: Decimal
) -> SubscriptionPeriod:
    return SubscriptionPeriod(
        subscription_id=subscription.id,
        starts_on=start,
        ends_on=period_end(start, months),
        amount=price * months,
        currency="USD",
    )


def now_utc() -> datetime:
    return datetime.now(UTC)


__all__ = [
    "ALL_FEATURES",
    "FEATURE_CODES",
    "FEATURE_LABELS",
    "EffectiveSubscription",
    "add_months",
    "effective_status",
    "effective_subscription",
    "enforce_limit",
    "feature_allowed",
    "feature_for_permission",
    "limits_payload",
    "load_subscription",
    "money",
    "new_period",
    "now_utc",
    "period_end",
    "plan_payload",
    "subscription_inactive",
    "subscription_summary",
    "usage_for",
]
